import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import helpers  # noqa: F401
import state
import watch

NOW = 1_800_000_000.0


def entry(**over):
    base = {"agent": "claude", "session": "s1", "cwd": "C:\\Work", "argv": ["claude", "--resume", "s1"],
            "tab": True, "job": None, "busy": False, "seen": NOW, "pid": 5, "start": 1}
    base.update(over)
    return base


def job(job_id, **over):
    return entry(session=f"sid-{job_id}", tab=False, job=job_id, argv=None, busy=True, **over)


def view(show="job", job_id="j1", seen=NOW):
    return {"show": show, "job": job_id if show == "job" else None, "cwd": "C:\\Work", "seen": seen}


class WhatATabShows(unittest.TestCase):
    jobs = {"j1": "fix the build", "j2": "twin", "j3": "twin"}

    def test_a_title_that_is_a_job_name_means_that_job(self):
        self.assertEqual(watch.shown("fix the build", self.jobs), ("job", "j1"))
        self.assertEqual(watch.shown("\u2733 fix the build", self.jobs), ("job", "j1"))

    def test_the_agents_view_is_recognised(self):
        self.assertEqual(watch.shown("claude agents", self.jobs), ("agents", None))
        self.assertEqual(watch.shown("1 awaiting input \u00b7 claude agents", self.jobs), ("agents", None))

    def test_unknown_or_ambiguous_titles_are_not_guessed(self):
        self.assertIsNone(watch.shown("twin", self.jobs))
        self.assertIsNone(watch.shown("PowerShell", self.jobs))
        self.assertIsNone(watch.shown(None, self.jobs))

    def test_only_a_claude_front_end_counts(self):
        names = {10: "pwsh.exe", 11: "claude.exe", 12: "claude.exe", 13: "claude.exe", 14: "claude.exe"}
        children = {10: [11], 11: [12], 12: [13]}
        lines = {11: ["claude"], 12: ["claude", "daemon", "run"], 13: ["claude", "--bg-pty-host", "x"]}
        self.assertEqual(watch.inside(10, children, names, lines.get, interactive=set()), "front-end")
        self.assertEqual(watch.inside(10, children, names, lines.get, interactive={11}), "chat")
        self.assertEqual(watch.inside(10, {10: []}, names, lines.get, interactive=set()), "bare")
        self.assertEqual(watch.inside(10, {10: [20]}, {20: "node.exe"}, lines.get, interactive=set()), "busy")

    def test_the_default_shell_through_scoop_is_still_bare(self):
        # scoop's pwsh.exe is a launcher that runs the real pwsh.exe as its child.
        names = {10: "pwsh.exe", 11: "pwsh.exe", 12: "python.exe", 13: "claude.exe", 14: "pwsh.exe"}
        lines = {10: ["C:\\Users\\u/scoop/shims\\pwsh.exe"], 13: ["claude", "agents"]}
        for children, expected in (({10: [11]}, "bare"), ({10: [11], 11: [12]}, "busy"),
                                   ({10: [11], 11: [13]}, "front-end"), ({10: [11], 11: [14]}, "busy")):
            self.assertEqual(watch.inside(10, children, names, lines.get, interactive=set()), expected, children)

    def test_a_second_shell_inside_a_real_one_is_busy(self):
        names = {10: "pwsh.exe", 11: "pwsh.exe"}
        lines = {10: ["C:\\Program Files\\PowerShell\\7\\pwsh.exe"]}
        self.assertEqual(watch.inside(10, {10: [11]}, names, lines.get, interactive=set()), "busy")

    def test_an_unreadable_title_keeps_the_previous_answer_and_old_views_age_out(self):
        views = {"t1": view(seen=NOW - 30), "t2": view(seen=NOW - 2 * 86400)}
        watch.merge_views(views, {"t1": None, "t3": ("agents", None, "C:\\Work")}, NOW)
        self.assertEqual(views["t1"], view(seen=NOW))
        self.assertEqual(views["t3"], view("agents", seen=NOW))
        self.assertNotIn("t2", views)


class AfterARestart(unittest.TestCase):
    def plan(self, views=None, tabs=(), terminals=None, shown_jobs=()):
        return watch.reopen_actions(views or {}, list(tabs), terminals or {}, set(shown_jobs))

    def test_an_emptied_terminal_gets_its_job_back_in_place(self):
        self.assertEqual(self.plan({"t1": view()}, terminals={"t1": "bare"}), [("type", "t1", "claude attach j1")])

    def test_an_agents_view_tab_comes_back_as_the_agents_view(self):
        self.assertEqual(self.plan({"t1": view("agents")}, terminals={"t1": "bare"}), [("type", "t1", "claude agents")])

    def test_nothing_is_typed_into_a_terminal_that_runs_something(self):
        for kind in ("front-end", "chat", "busy"):
            self.assertEqual(self.plan({"t1": view()}, terminals={"t1": kind}), [], kind)

    def test_a_terminal_that_is_gone_gets_a_new_tab(self):
        self.assertEqual(self.plan({"t1": view()}), [("tab", "C:\\Work", ["claude", "attach", "j1"])])

    def test_a_working_job_that_had_no_tab_gets_one_and_is_never_opened_twice(self):
        self.assertEqual(self.plan(tabs=[("job", job("j9"))]), [("tab", "C:\\Work", ["claude", "attach", "j9"])])
        self.assertEqual(self.plan({"t1": view()}, tabs=[("job", job("j1"))], terminals={"t1": "bare"}),
                         [("type", "t1", "claude attach j1")])

    def test_a_job_something_already_shows_is_left_alone(self):
        self.assertEqual(self.plan({"t1": view()}, terminals={"t1": "bare"}, shown_jobs=["j1"]), [])

    def test_a_chat_the_hook_saved_is_opened_with_its_own_command(self):
        self.assertEqual(self.plan(tabs=[("tab", entry())]), [("tab", "C:\\Work", ["claude", "--resume", "s1"])])

    def test_working_and_shown_jobs_are_stopped_first_so_they_do_not_carry_on(self):
        data = {"sessions": {"claude:a": job("j1"), "claude:b": job("j2", pid=6),
                             "claude:c": job("j3", pid=7, seen=NOW - 600)},
                "views": {"t1": view(job_id="j4"), "t2": view("agents")}}
        self.assertEqual(watch.jobs_to_stop(data, NOW, running={"j2"}), ["j1", "j4"])


class WhenAStepFails(unittest.TestCase):
    def test_a_job_that_could_not_be_stopped_is_listed_not_attached_to(self):
        agents = ["claude", "agents"]
        self.assertEqual(watch.reopen_actions({"t1": view()}, [], {"t1": "bare"}, set(), unsafe={"j1"}),
                         [("type", "t1", "claude agents")])
        self.assertEqual(watch.reopen_actions({"t1": view()}, [], {}, set(), unsafe={"j1"}),
                         [("tab", "C:\\Work", agents)])
        self.assertEqual(watch.reopen_actions({}, [("job", job("j8")), ("job", job("j9"))], {}, set(),
                                              unsafe={"j8", "j9"}), [("tab", "C:\\Work", agents)])
        self.assertEqual(watch.reopen_actions({"t1": view("agents")}, [("job", job("j9"))], {"t1": "bare"}, set(),
                                              unsafe={"j9"}), [("type", "t1", "claude agents")])

    def test_stopping_reports_the_jobs_that_did_not_stop(self):
        def run(command, timeout=60):
            return subprocess.CompletedProcess(command, int(command[2] == "j2"), "", "")

        with mock.patch.object(watch, "_run", run), mock.patch.object(watch, "log"):
            self.assertEqual(watch._stop_jobs(["j1", "j2"]), {"j2"})

    def test_a_slow_or_missing_program_fails_that_step_only(self):
        self.assertNotEqual(watch._run([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.5).returncode, 0)
        self.assertNotEqual(watch._run(["kanchy-no-such-program"]).returncode, 0)

    def test_a_folder_that_is_gone_falls_back_to_home(self):
        seen = []

        def run(command, timeout=60):
            seen.append(json.loads(command[3])["folder"])
            return subprocess.CompletedProcess(command, 0, "", "")

        with mock.patch.object(watch, "_run", run):
            watch._open_tab("Z:\\no\\such\\folder", ["claude", "agents"])
        self.assertEqual(seen, [os.path.expanduser("~")])


class Restart:
    """A restart played out on a fake clock: what Herdr has brought back by each second.

    `inside(now)` maps live terminals to what runs in them, `screen(terminal, now)` is what each
    one shows and `live(now)` the chats running again. Every program restore() would call is
    recorded with the second it was called at. It also stands in for the Herdr window, which
    the person closes at `quits_at`.
    """

    def __init__(self, test, views=None, sessions=None, inside=None, screen=None, live=None,
                 command_lines=(), stop_code=0, quits_at=None, quits_on_tab=False):
        folder = tempfile.TemporaryDirectory()
        test.addCleanup(folder.cleanup)
        os.environ["RESUME_STATE_FILE"] = os.path.join(folder.name, "state.json")
        test.addCleanup(os.environ.pop, "RESUME_STATE_FILE", None)
        self.home, self.now = folder.name, 0.0
        views = {t: {**v, "cwd": self.home} for t, v in (views or {}).items()}
        sessions = {f"claude:{e['session']}": {**e, "cwd": self.home} for e in sessions or []}
        state.update(lambda data: data.update(heartbeat=NOW, views=views, sessions=sessions))
        self.inside = inside or (lambda now: dict.fromkeys(views, "bare"))
        self.screen = screen or (lambda terminal, now: "PS C:\\Work>")
        self.live = live or (lambda now: set())
        self.command_lines, self.stop_code = list(command_lines), stop_code
        self.calls, self.typed, self.tabs = [], [], []
        self.quits_at, self.quits_on_tab, self.finished = quits_at, quits_on_tab, None

    def closed(self, seconds=0):
        self.now = self.now + seconds if self.quits_at is None else min(self.now + seconds, self.quits_at)
        return self.quits_at is not None and self.now >= self.quits_at

    def monotonic(self):
        return self.now

    def run_command(self, command, timeout=60):
        self.calls.append(command)
        code, out = 0, ""
        if command[:2] == ["claude", "stop"]:
            code = self.stop_code
        elif command[:2] == ["hc", "read"]:
            out = self.screen(command[-1], self.now)
        elif command[:2] == ["hc", "send"]:
            self.typed.append((self.now, command[2], command[3]))
        elif command[1:3] == ["do", "tab.new"]:
            self.tabs.append((self.now, json.loads(command[3])["argv"]))
            if self.quits_on_tab:
                self.quits_at = self.now
        return subprocess.CompletedProcess(command, code, out, "")

    def restore(self):
        with mock.patch.multiple(
                watch, _run=self.run_command, time=self, claude_files=lambda: [],
                agent_command_lines=lambda: self.command_lines,
                live_sessions=lambda *a, **k: self.live(self.now), _window_answers=lambda window: True,
                terminals=lambda files: {t: (kind, "", self.home) for t, kind in self.inside(self.now).items()},
                log=lambda text: None):
            self.finished = watch.restore(self)
        return self


class TheWholeRestore(unittest.TestCase):
    def run_restore(self, stop_code):
        return Restart(self, views={"t1": view(), "t2": view("agents")}, sessions=[job("j1"), entry()],
                       stop_code=stop_code).restore()

    def test_stops_first_then_attaches_and_reopens_the_chat(self):
        ran = self.run_restore(stop_code=0)
        self.assertEqual(ran.calls[0], ["claude", "stop", "j1"])
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude attach j1"), ("t2", "claude agents")])
        self.assertEqual([argv for _, argv in ran.tabs], [["claude", "--resume", "s1"]])

    def test_a_failed_stop_never_attaches_and_the_rest_still_comes_back(self):
        ran = self.run_restore(stop_code=1)
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude agents"), ("t2", "claude agents")])
        self.assertEqual([argv for _, argv in ran.tabs], [["claude", "--resume", "s1"]])


class WhileHerdrComesBack(unittest.TestCase):
    """The window is open and empty until the views are back, so none of this may wait on a timer."""

    def test_a_view_is_reopened_as_soon_as_its_shell_is_waiting(self):
        ran = Restart(self, views={"t1": view()}).restore()
        self.assertEqual(ran.typed, [(1.0, "t1", "claude attach j1")])
        self.assertLess(ran.now, 5)

    def test_a_shell_that_is_still_starting_is_not_typed_into(self):
        ran = Restart(self, views={"t1": view()},
                      screen=lambda terminal, now: "" if now < 10 else "PS C:\\Work>").restore()
        self.assertEqual([at for at, *_ in ran.typed], [11.0])

    def test_a_terminal_is_typed_into_once_even_while_it_still_looks_empty(self):
        ran = Restart(self, views={"t1": view()}, sessions=[entry()]).restore()  # s1 keeps it waiting
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude attach j1")])

    def test_a_terminal_herdr_has_not_brought_back_yet_is_waited_for(self):
        ran = Restart(self, views={"t1": view()}, inside=lambda now: {} if now < 5 else {"t1": "bare"}).restore()
        self.assertEqual(ran.typed, [(6.0, "t1", "claude attach j1")])
        self.assertEqual(ran.tabs, [])

    def test_a_terminal_that_never_comes_back_gets_a_new_tab_after_the_wait(self):
        ran = Restart(self, views={"t1": view()}, inside=lambda now: {}).restore()
        self.assertEqual(ran.tabs, [(watch.SETTLE_SECONDS, ["claude", "attach", "j1"])])

    def test_quitting_part_way_leaves_the_rest_for_the_next_time(self):
        ran = Restart(self, views={"t1": view()}, sessions=[entry()], quits_at=10).restore()
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude attach j1")])
        self.assertEqual((ran.tabs, ran.finished, ran.now), ([], False, 10))

    def test_quitting_as_the_wait_ends_opens_no_tabs(self):
        ran = Restart(self, views={"t1": view()}, inside=lambda now: {}, quits_at=watch.SETTLE_SECONDS).restore()
        self.assertEqual((ran.tabs, ran.finished), ([], False))

    def test_quitting_while_tabs_are_opening_stops_and_keeps_the_record(self):
        ran = Restart(self, views={"t1": view(), "t2": view("agents")}, inside=lambda now: {},
                      quits_on_tab=True).restore()
        self.assertEqual((len(ran.tabs), ran.finished), (1, False))
        ran = Restart(self, views={"t1": view()}, inside=lambda now: {}, quits_on_tab=True).restore()
        self.assertEqual((len(ran.tabs), ran.finished), (1, False))  # the last one may not have opened

    def test_an_idle_job_is_stopped_too_because_the_last_save_may_be_old(self):
        # Agents keep running after Herdr is closed, so "idle" at the last save says little.
        idle = entry(session="sid-j5", tab=False, job="j5", argv=None, busy=False)
        ran = Restart(self, sessions=[idle]).restore()
        self.assertIn(["claude", "stop", "j5"], ran.calls)
        self.assertEqual((ran.typed, ran.tabs), ([], []))

    def test_a_job_that_would_not_stop_is_never_attached_even_if_it_looked_idle(self):
        idle = entry(session="sid-j1", tab=False, job="j1", argv=None, busy=False)
        ran = Restart(self, views={"t1": view()}, sessions=[idle], stop_code=1).restore()
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude agents")])

    def test_a_restore_that_runs_to_the_end_says_so(self):
        self.assertTrue(Restart(self, views={"t1": view()}).restore().finished)

    def test_a_chat_herdr_brings_back_late_is_not_opened_twice(self):
        ran = Restart(self, sessions=[entry()], live=lambda now: {"s1"} if now >= 30 else set()).restore()
        self.assertEqual(ran.tabs, [])
        self.assertEqual(ran.now, 30)

    def test_a_chat_herdr_does_not_bring_back_is_opened_after_the_full_wait(self):
        ran = Restart(self, views={"t1": view()}, sessions=[entry()]).restore()
        self.assertEqual(ran.typed[0][0], 1.0)
        self.assertEqual(ran.tabs, [(watch.SETTLE_SECONDS, ["claude", "--resume", "s1"])])

    def test_a_view_something_already_shows_is_not_typed_again(self):
        ran = Restart(self, views={"t1": view()}, command_lines=[["claude", "attach", "j1"]]).restore()
        self.assertEqual((ran.typed, ran.tabs), ([], []))

    def test_an_agents_view_typed_early_is_not_opened_a_second_time(self):
        ran = Restart(self, views={"t1": view()}, sessions=[job("j1"), job("j9")], stop_code=1).restore()
        self.assertEqual([what[1:] for what in ran.typed], [("t1", "claude agents")])
        self.assertEqual(ran.tabs, [])


class Window:
    """A window that stays open for `looks` waits, then is closed."""

    def __init__(self, looks):
        self.looks, self.waits = looks, []

    def closed(self, seconds=0):
        self.waits.append(seconds)
        self.looks -= 1
        return self.looks < 0


class StartingWithHerdr(unittest.TestCase):
    def test_terminals_were_lost_only_if_the_engine_started_after_the_last_save(self):
        self.assertTrue(watch.needs_restore(NOW, NOW + 60))
        self.assertTrue(watch.needs_restore(NOW, None))  # no terminal came back at all
        self.assertFalse(watch.needs_restore(NOW, NOW - 3600))  # the window was only closed and opened again
        self.assertFalse(watch.needs_restore(None, NOW))  # nothing was ever saved

    def test_the_engine_is_as_old_as_its_oldest_holder(self):
        status = {"holders": [{"pid": 2}, {"pid": 1}, {"pid": 3}]}
        filetime = {1: (NOW + 11644473600) * 1e7, 2: (NOW + 11644473600 + 50) * 1e7, 3: None}

        def run(command, timeout=60):
            return subprocess.CompletedProcess(command, 0, json.dumps(status), "")

        with mock.patch.object(watch, "_run", run), mock.patch.object(watch.winproc, "start_time", filetime.get):
            self.assertAlmostEqual(watch.engine_started(), NOW, places=2)
            status["holders"] = []
            self.assertIsNone(watch.engine_started())
            status["pid"] = 2  # an engine with no terminals is as old as its core
            self.assertAlmostEqual(watch.engine_started(), NOW + 50, places=2)
            status.update(holders=[{"pid": 1}], pid=2)  # an update replaces the core, not the holder
            self.assertAlmostEqual(watch.engine_started(), NOW, places=2)

    def test_it_never_starts_herdr(self):
        def run(command, timeout=60):
            return subprocess.CompletedProcess(command, 1, "", "no window")

        with mock.patch.object(watch, "_run", run), \
                mock.patch.object(watch.subprocess, "Popen", side_effect=AssertionError("started a program")):
            self.assertFalse(watch._window_answers(Window(looks=2)))

    def follow(self, looks, shutting_down=lambda: False):
        scans = []
        with mock.patch.multiple(watch, scan=lambda: scans.append(1), shutting_down=shutting_down,
                                 log=lambda text: None):
            window = Window(looks)
            watch.follow(window)
        return len(scans), window.waits

    def test_it_saves_while_the_window_is_open_and_once_more_when_it_is_closed(self):
        self.assertEqual(self.follow(looks=2), (4, [watch.SCAN_SECONDS] * 3))

    def test_a_window_closed_by_a_shutdown_is_not_saved_over_the_last_full_picture(self):
        answers = iter([False, True])
        self.assertEqual(self.follow(looks=0, shutting_down=lambda: next(answers))[0], 1)

    def run_watcher(self, needed, finished):
        did = []
        with mock.patch.multiple(watch, wait_for_engine=lambda window: None, needs_restore=lambda *a: needed,
                                 restore=lambda window: did.append("restore") or finished,
                                 follow=lambda window: did.append("follow"), log=lambda text: None), \
                mock.patch.object(watch.state, "load", lambda: {"heartbeat": NOW}):
            watch.run(Window(looks=1))
        return did

    def test_it_restores_then_keeps_saving(self):
        self.assertEqual(self.run_watcher(needed=True, finished=True), ["restore", "follow"])
        self.assertEqual(self.run_watcher(needed=False, finished=True), ["follow"])

    def test_after_quitting_part_way_nothing_is_saved_so_the_next_open_finishes(self):
        self.assertEqual(self.run_watcher(needed=True, finished=False), ["restore"])

    def test_nothing_is_recorded_while_the_engine_is_down(self):
        with mock.patch.object(watch, "engine_running", lambda: False), \
                mock.patch.object(watch.state, "update", side_effect=AssertionError("saved")):
            watch.scan()


class OneWatcher(unittest.TestCase):
    def start(self, *windows):
        held, waited, ran = set(), [], []

        def own(name, seconds):
            if name in held:
                waited.append(seconds)
                return False
            held.add(name)
            return True

        with mock.patch.multiple(watch.winproc, own_mutex=own, Window=lambda pid: pid), \
                mock.patch.object(watch, "run", ran.append):
            for window in windows:
                watch.main(["--window", str(window)])
        return ran, waited

    def test_a_window_gets_one_however_often_its_mod_asks(self):
        # Herdr reloads every mod whenever a file in its folder is saved.
        self.assertEqual(self.start(7, 7), ([7], [0]))

    def test_the_next_window_waits_for_the_last_ones_to_finish(self):
        self.assertEqual(self.start(7, 8), ([7], [120]))


class AlreadyRunning(unittest.TestCase):
    def test_counts_claude_records_live_entries_and_command_lines(self):
        files = [{"pid": 1, "procStart": "9", "sessionId": "from-record"},
                 {"pid": 2, "procStart": "9", "sessionId": "dead-record"}]
        data = {"sessions": {"codex:x": entry(agent="codex", session="from-ledger", pid=3, start=9)}}
        lines = [["codex.exe", "resume", "from-command-line"]]
        live = watch.live_sessions(data, files, lines, ["from-command-line", "absent"],
                                   alive=lambda pid, start: pid in (1, 3))
        self.assertEqual(live, {"from-record", "from-ledger", "from-command-line"})


class Pruning(unittest.TestCase):
    def test_forgets_sessions_gone_for_more_than_a_day(self):
        data = {"sessions": {"claude:old": entry(session="old", seen=NOW - 2 * 86400, pid=1),
                             "claude:recent": entry(session="recent", seen=NOW - 60, pid=2)}}
        state.merge_scan(data, [], NOW, lambda pid, start: False)
        self.assertEqual(list(data["sessions"]), ["claude:recent"])

    def test_prewarmed_spare_workers_are_not_chats(self):
        data = {"sessions": {}}
        state.merge_scan(data, [{"pid": 7, "procStart": "5", "sessionId": "s", "kind": "bg", "jobId": "j",
                                 "spare": True, "status": "idle"}], NOW, lambda pid, start: True)
        self.assertEqual(data["sessions"], {})


class Saving(unittest.TestCase):
    def test_the_file_is_on_disk_before_it_replaces_the_old_one(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.environ["RESUME_STATE_FILE"] = os.path.join(folder.name, "state.json")
        self.addCleanup(os.environ.pop, "RESUME_STATE_FILE")
        steps, replace = [], os.replace
        with mock.patch.object(state.os, "fsync", lambda fd: steps.append("fsync")), \
                mock.patch.object(state.os, "replace", lambda a, b: (steps.append("replace"), replace(a, b))):
            state.update(lambda data: None)
        self.assertEqual(steps, ["fsync", "replace"])


class Logging(unittest.TestCase):
    def test_an_error_repeating_every_scan_is_written_once(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.environ["RESUME_STATE_FILE"] = os.path.join(folder.name, "state.json")
        self.addCleanup(os.environ.pop, "RESUME_STATE_FILE")
        for text in ("scan failed: x", "scan failed: x", "scan failed: y"):
            watch.log(text)
        with open(os.path.join(folder.name, "watch.log"), encoding="utf-8") as f:
            self.assertEqual(len(f.readlines()), 2)


if __name__ == "__main__":
    unittest.main()
