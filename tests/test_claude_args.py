import unittest

import helpers  # noqa: F401
import claude_args

SID = "00000000-0000-4000-8000-000000000001"


class ResumeCommand(unittest.TestCase):
    def test_plain_claude_resumes_that_conversation(self):
        self.assertEqual(claude_args.resume_argv(["claude"], SID), ["claude", "--resume", SID])

    def test_never_replays_the_first_prompt(self):
        argv = claude_args.resume_argv(["claude", "--model", "opus", "delete the old build"], SID)
        self.assertEqual(argv, ["claude", "--resume", SID, "--model", "opus"])

    def test_keeps_launch_flags_and_drops_old_session_choices(self):
        argv = claude_args.resume_argv(
            ["C:/x/claude.exe", "-c", "--dangerously-skip-permissions", "--add-dir", "C:/a", "C:/b",
             "--settings=C:/s.json", "--resume", "old-id", "--fork-session"], SID)
        self.assertEqual(argv, ["claude", "--resume", SID, "--dangerously-skip-permissions",
                                "--add-dir", "C:/a", "C:/b", "--settings=C:/s.json"])

    def test_keeps_the_permission_mode_in_use_now(self):
        argv = claude_args.resume_argv(["claude", "--permission-mode", "plan"], SID, "acceptEdits")
        self.assertEqual(argv, ["claude", "--resume", SID, "--permission-mode", "acceptEdits"])

    def test_drops_a_value_herdr_would_reject_for_control_characters(self):
        argv = claude_args.resume_argv(["claude", "--append-system-prompt", "line one\nline two", "--verbose"], SID)
        self.assertEqual(argv, ["claude", "--resume", SID, "--verbose"])

    def test_print_mode_is_not_a_session_to_bring_back(self):
        self.assertTrue(claude_args.is_one_shot(["claude", "-p", "hi"]))
        self.assertTrue(claude_args.is_one_shot(["claude", "--print"]))
        self.assertFalse(claude_args.is_one_shot(["claude", "--model", "opus"]))


if __name__ == "__main__":
    unittest.main()
