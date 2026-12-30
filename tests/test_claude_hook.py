import base64
import os
import tempfile
import unittest

import helpers  # noqa: F401
import claude_hook
import state

SID = "00000000-0000-4000-8000-000000000001"


class SessionStart(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.environ["RESUME_STATE_FILE"] = os.path.join(folder.name, "state.json")
        self.addCleanup(os.environ.pop, "RESUME_STATE_FILE")
        self.sent = []
        # This test process stands in for claude.exe; only the console write is replaced.
        self.cmdline = ["claude", "--model", "opus"]

    def run_hook(self, env, kind="interactive", **payload):
        data = {"hook_event_name": "SessionStart", "source": "startup", "session_id": SID, "cwd": "C:\\Work", **payload}
        claude_hook.handle(data, env, claude_pid=os.getpid(), cmdline=self.cmdline, kind=kind,
                           send=lambda pid, text: self.sent.append((pid, text)))
        return state.load()["sessions"]

    def test_registers_the_resume_command_and_logs_the_tab(self):
        sessions = self.run_hook({"OSC7577_TOKEN": "t" * 32})
        self.assertEqual(sessions[f"claude:{SID}"]["argv"], ["claude", "--resume", SID, "--model", "opus"])
        self.assertTrue(sessions[f"claude:{SID}"]["tab"])
        (pid, text), = self.sent
        self.assertEqual(pid, os.getpid())
        self.assertIn(base64.b64encode(SID.encode()).decode(), text)

    def test_does_nothing_outside_herdr(self):
        self.assertEqual(self.run_hook({}), {})
        self.assertEqual(self.sent, [])

    def test_does_nothing_for_background_jobs_and_subagents(self):
        self.assertEqual(self.run_hook({"OSC7577_TOKEN": "t" * 32}, kind="bg"), {})
        self.assertEqual(self.run_hook({"OSC7577_TOKEN": "t" * 32}, agent_id="abc"), {})
        self.assertEqual(self.sent, [])

    def test_a_tab_started_from_inside_a_job_is_still_a_tab(self):
        # Herdr can inherit CLAUDE_JOB_DIR from whatever started it; Claude's own record decides.
        sessions = self.run_hook({"OSC7577_TOKEN": "t" * 32, "CLAUDE_JOB_DIR": "x"}, kind="interactive")
        self.assertIn(f"claude:{SID}", sessions)

    def test_falls_back_to_the_job_folder_when_claude_left_no_record(self):
        self.assertEqual(self.run_hook({"OSC7577_TOKEN": "t" * 32, "CLAUDE_JOB_DIR": "x"}, kind=None), {})

    def test_does_nothing_for_print_mode(self):
        self.cmdline = ["claude", "-p", "hello"]
        self.assertEqual(self.run_hook({"OSC7577_TOKEN": "t" * 32}), {})


if __name__ == "__main__":
    unittest.main()
