import unittest

import helpers  # noqa: F401  (puts resume/ on the path)
import report

TOKEN = "dummy-token-replace-me"
NOW = 1795543200


class ReportMatchesHerdrCore(unittest.TestCase):
    """The expected bodies are the published vectors in herdr-core's resume/protocol.rs."""

    def test_signs_the_published_nvim_report(self):
        argv = ["nvim", "-S", "/home/user/.local/state/nvim/sessions/8f2c1d.vim"]
        self.assertEqual(
            report.sequence(74877, argv, None, TOKEN, NOW),
            "\x1b]7577;pid=74877:time=1795543200:argv=bnZpbQ==,LVM=,"
            "L2hvbWUvdXNlci8ubG9jYWwvc3RhdGUvbnZpbS9zZXNzaW9ucy84ZjJjMWQudmlt:"
            "mac=9dbb99bfb856749a87563839d7ce9062818d78cf25909db93f309e0cd3b1909b\x1b\\",
        )

    def test_signs_the_published_report_with_a_folder(self):
        self.assertEqual(
            report.sequence(74877, ["lazygit"], "/home/user/src/project", TOKEN, NOW),
            "\x1b]7577;pid=74877:time=1795543200:argv=bGF6eWdpdA==:cwd=L2hvbWUvdXNlci9zcmMvcHJvamVjdA==:"
            "mac=35cb909805c380336efd3689a125acc774a9dec8422a1d21492ebec06ca758e1\x1b\\",
        )

    def test_signs_the_published_clear(self):
        self.assertEqual(
            report.clear(74877, TOKEN, NOW),
            "\x1b]7577;pid=74877:time=1795543200:clear=1:"
            "mac=c30603369f98fef581a4098be889175b0c74f0641e49f8b25f4326cb38f97c93\x1b\\",
        )

    def test_refuses_a_report_herdr_would_drop_for_size(self):
        with self.assertRaises(ValueError):
            report.sequence(1, ["claude", "--append-system-prompt", "x" * 9000], None, TOKEN, NOW)


if __name__ == "__main__":
    unittest.main()
