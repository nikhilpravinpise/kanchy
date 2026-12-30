import json
import os
import sqlite3
import tempfile
import time
import unittest

import helpers  # noqa: F401
import launcher


class WhatGetsRegistered(unittest.TestCase):
    def test_one_off_commands_pass_straight_through(self):
        for agent, args in [("codex", ["exec", "fix it"]), ("codex", ["--version"]), ("codex", ["login"]),
                            ("opencode", ["run", "hi"]), ("opencode", ["auth", "list"]),
                            ("agy", ["-p", "hi"]), ("agy", ["models"])]:
            self.assertFalse(launcher.is_interactive(agent, args), (agent, args))

    def test_chats_are_tracked(self):
        for agent, args in [("codex", []), ("codex", ["--no-daemon"]), ("codex", ["resume", "abc"]),
                            ("codex", ["--model", "exec"]), ("opencode", []), ("agy", ["--continue"])]:
            self.assertTrue(launcher.is_interactive(agent, args), (agent, args))

    def test_reopens_the_same_conversation_with_the_same_launch_flags(self):
        self.assertEqual(launcher.resume_args("codex", ["--no-daemon", "-m", "gpt", "do the thing"], "S1"),
                         ["resume", "S1", "--no-daemon", "-m", "gpt"])
        self.assertEqual(launcher.resume_args("codex", ["resume", "S0", "--no-daemon"], "S1"),
                         ["resume", "S1", "--no-daemon"])
        self.assertEqual(launcher.resume_args("opencode", ["--session", "old", "--model", "x/y"], "S1"),
                         ["--session", "S1", "--model", "x/y"])
        self.assertEqual(launcher.resume_args("agy", ["--continue", "--dangerously-skip-permissions"], "S1"),
                         ["--conversation", "S1", "--dangerously-skip-permissions"])

    def test_continue_the_last_chat_is_kept_while_its_id_is_unknown(self):
        self.assertEqual(launcher.resume_args("codex", ["resume", "--last"], None), ["resume", "--last"])
        self.assertEqual(launcher.resume_args("codex", ["resume", "--no-daemon"], None), ["resume", "--no-daemon"])
        self.assertEqual(launcher.resume_args("opencode", ["-c"], None), ["--continue"])
        self.assertEqual(launcher.resume_args("agy", ["--continue", "-i", "do it"], None), ["--continue"])

    def test_never_replays_a_prompt_before_the_conversation_exists(self):
        self.assertEqual(launcher.resume_args("agy", ["-i", "delete things", "--model", "m"], None), ["--model", "m"])

    def test_session_id_given_on_the_command_line(self):
        self.assertEqual(launcher.given_session("codex", ["resume", "abc-1", "--no-daemon"]), "abc-1")
        self.assertEqual(launcher.given_session("opencode", ["-s", "ses_1"]), "ses_1")
        self.assertEqual(launcher.given_session("agy", ["--conversation=c-1"]), "c-1")
        self.assertIsNone(launcher.given_session("codex", ["resume", "--last"]))


class KeepsTheRecordThroughAShutdown(unittest.TestCase):
    def test_forgets_only_when_the_person_quit_the_agent(self):
        self.assertTrue(launcher.quit_by_person(0, shutting_down=False))
        self.assertTrue(launcher.quit_by_person(1, shutting_down=False))
        self.assertFalse(launcher.quit_by_person(0, shutting_down=True))
        self.assertFalse(launcher.quit_by_person(0xC000013A, shutting_down=False))  # console closed under it
        self.assertFalse(launcher.quit_by_person(0x40010004, shutting_down=False))  # ended by Windows


class FindsTheNewConversation(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = folder.name

    def test_codex_rollout_for_this_folder_only(self):
        day = os.path.join(self.home, ".codex", "sessions", "2026", "12", "30")
        os.makedirs(day)
        for name, cwd in [("mine", "C:\\Work"), ("other", "C:\\Else")]:
            with open(os.path.join(day, f"rollout-{name}.jsonl"), "w") as f:
                f.write(json.dumps({"type": "session_meta", "payload": {"id": name, "cwd": cwd}}) + "\n")
        self.assertEqual(launcher.new_sessions("codex", "c:\\work", 0, self.home), ["mine"])
        self.assertEqual(launcher.new_sessions("codex", "c:\\work", 2e10, self.home), [])

    def test_opencode_top_level_session_for_this_folder(self):
        folder = os.path.join(self.home, ".local", "share", "opencode")
        os.makedirs(folder)
        db = sqlite3.connect(os.path.join(folder, "opencode.db"))
        db.execute("create table session_v2 (id text, directory text, parent_id text, time_created integer, "
                   "time_updated integer, agent text)")
        db.executemany("insert into session_v2 values (?,?,?,?,?,?)",
                       [("old", "C:/Work", None, 1000, 1000, "build"), ("new", "C:/Work", None, 9000, 9000, "build"),
                        ("child", "C:/Work", "new", 9500, 9500, "general"),
                        ("headless-run", "C:/Work", None, 9600, 9600, None),
                        ("reopened", "C:/Work", None, 2000, 9900, "build")])
        db.commit()
        db.close()
        self.assertEqual(launcher.new_sessions("opencode", "C:\\Work", 5, self.home), ["new"])
        self.assertEqual(launcher.new_sessions("opencode", "C:\\Work", 9.8, self.home, touched=True), ["reopened"])

    def rollout(self, name, **meta):
        day = os.path.join(self.home, ".codex", "sessions", "2026", "12", "30")
        os.makedirs(day, exist_ok=True)
        path = os.path.join(day, f"rollout-{name}.jsonl")
        with open(path, "w") as f:
            f.write(json.dumps({"type": "session_meta", "payload": {"id": name, "cwd": "C:\\Work", **meta}}) + "\n")
        return path

    def test_headless_and_editor_codex_runs_are_not_the_chat_in_this_tab(self):
        self.rollout("chat", thread_source="user", source="cli", originator="codex-tui")
        self.rollout("run", thread_source="user", source="exec", originator="codex_exec")
        self.rollout("editor", thread_source="user", source="vscode", originator="codex_vscode")
        self.assertEqual(launcher.new_sessions("codex", "C:\\Work", 0, self.home), ["chat"])

    def test_a_reopened_old_chat_is_found_once_it_is_written_to(self):
        os.environ["RESUME_STATE_FILE"] = os.path.join(self.home, "state.json")
        self.addCleanup(os.environ.pop, "RESUME_STATE_FILE")
        path = self.rollout("old", originator="codex-tui")
        since = time.time() + 10
        self.assertIsNone(launcher._current_session("codex", "C:\\Work", since, None, self.home))
        os.utime(path, (since + 100, since + 100))
        self.assertEqual(launcher._current_session("codex", "C:\\Work", since, None, self.home), "old")
        self.assertEqual(launcher._current_session("codex", "C:\\Work", since, "mine", self.home), "mine")

    def test_agy_conversation_from_its_history(self):
        folder = os.path.join(self.home, ".gemini", "antigravity-cli")
        os.makedirs(folder)
        with open(os.path.join(folder, "history.jsonl"), "w") as f:
            f.write(json.dumps({"timestamp": 9000, "workspace": "C:\\Work", "display": "/model"}) + "\n")
            f.write(json.dumps({"timestamp": 9100, "workspace": "C:\\Work", "conversationId": "c-1"}) + "\n")
        self.assertEqual(launcher.new_sessions("agy", "C:\\Work", 5, self.home), ["c-1"])


if __name__ == "__main__":
    unittest.main()
