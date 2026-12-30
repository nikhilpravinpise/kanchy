import os
import subprocess
import sys
import tempfile
import unittest

import helpers
import state

NOW = 1_800_000_000.0


def entry(session, **over):
    base = {"agent": "claude", "session": session, "cwd": "C:\\Work", "argv": ["claude", "--resume", session],
            "pid": 100, "start": 1, "tab": True, "job": None, "busy": False, "seen": NOW}
    base.update(over)
    return base


class Ledger(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "state.json")
        os.environ["RESUME_STATE_FILE"] = self.path
        self.addCleanup(os.environ.pop, "RESUME_STATE_FILE")

    def test_concurrent_writers_lose_nothing(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import state\n"
                "for i in range(25): state.record({'agent': 'claude', 'session': f'{sys.argv[2]}-{i}', 'pid': 0})")
        procs = [subprocess.Popen([sys.executable, "-c", code, helpers.RESUME, str(n)]) for n in range(4)]
        for p in procs:
            self.assertEqual(p.wait(60), 0)
        self.assertEqual(len(state.load()["sessions"]), 100)

    def test_a_new_conversation_in_the_same_process_replaces_the_old_one(self):
        state.record(entry("before-clear"))
        state.record(entry("after-clear"))
        self.assertEqual(list(state.load()["sessions"]), ["claude:after-clear"])

    def test_a_broken_file_is_kept_aside_not_silently_emptied(self):
        with open(self.path, "w") as f:
            f.write("{not json")
        self.assertEqual(state.load()["sessions"], {})
        state.record(entry("a"))
        self.assertTrue(any(n.startswith("state.json.corrupt") for n in os.listdir(os.path.dirname(self.path))))


class RestorePlan(unittest.TestCase):
    def plan(self, *entries, heartbeat=NOW, live=()):
        sessions = {f"{e['agent']}:{e['session']}": e for e in entries}
        return [(kind, e["session"]) for kind, e in state.restore_plan(sessions, heartbeat, set(live))]

    def test_reopens_a_tab_that_was_open_at_shutdown(self):
        self.assertEqual(self.plan(entry("a")), [("tab", "a")])

    def test_leaves_alone_what_herdr_already_brought_back(self):
        self.assertEqual(self.plan(entry("a"), live=["a"]), [])

    def test_leaves_alone_what_was_quit_before_shutdown(self):
        self.assertEqual(self.plan(entry("a", seen=NOW - 600)), [])

    def test_reopens_only_background_jobs_that_were_working(self):
        self.assertEqual(
            self.plan(entry("busy", tab=False, job="j1", busy=True, argv=None),
                      entry("done", tab=False, job="j2", busy=False, argv=None, pid=101)),
            [("job", "busy")])

    def test_ignores_claude_outside_herdr(self):
        self.assertEqual(self.plan(entry("elsewhere", tab=False, job=None)), [])

    def test_first_run_has_nothing_to_restore(self):
        self.assertEqual(self.plan(entry("a"), heartbeat=None), [])


class Scan(unittest.TestCase):
    def test_tracks_background_jobs_from_claude_session_files(self):
        data = {"sessions": {}}
        files = [{"pid": 7, "procStart": "55", "sessionId": "s1", "kind": "bg", "jobId": "abcd1234",
                  "status": "busy", "cwd": "C:\\Work"}]
        state.merge_scan(data, files, NOW, lambda pid, start: True)
        e = data["sessions"]["claude:s1"]
        self.assertEqual((e["job"], e["busy"], e["tab"], e["seen"]), ("abcd1234", True, False, NOW))
        self.assertEqual(data["heartbeat"], NOW)

    def test_an_interactive_session_outside_herdr_is_not_tracked(self):
        data = {"sessions": {}}
        state.merge_scan(data, [{"pid": 7, "procStart": "55", "sessionId": "s1", "kind": "interactive",
                                 "status": "idle"}], NOW, lambda pid, start: True)
        self.assertEqual(data["sessions"], {})

    def test_refreshes_only_entries_whose_process_still_runs(self):
        data = {"sessions": {"claude:a": entry("a", seen=NOW - 100), "codex:b": entry("b", agent="codex", pid=9, seen=NOW - 100)}}
        state.merge_scan(data, [], NOW, lambda pid, start: pid == 100)
        self.assertEqual(data["sessions"]["claude:a"]["seen"], NOW)
        self.assertEqual(data["sessions"]["codex:b"]["seen"], NOW - 100)


if __name__ == "__main__":
    unittest.main()
