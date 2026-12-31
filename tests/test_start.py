import os
import unittest
from unittest import mock

import helpers  # noqa: F401
import start


class StartedByTheWindow(unittest.TestCase):
    def run_start(self, env, window=4321):
        launched = []
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(start.winproc, "find_ancestor", lambda pid, name: window), \
                mock.patch.object(start.subprocess, "Popen", lambda argv, **how: launched.append((argv, how))), \
                mock.patch.object(start.watch, "log", lambda text: None):
            code = start.main()
        return code, launched

    def test_it_starts_one_watcher_for_that_window_and_lets_go_of_it(self):
        code, [(argv, how)] = self.run_start({"USERPROFILE": "C:\\Users\\u"})
        self.assertEqual(code, 0)
        self.assertEqual(argv[-2:], ["--window", "4321"])
        self.assertTrue(argv[-3].endswith("watch.py"))
        self.assertTrue(how["creationflags"] & start.subprocess.DETACHED_PROCESS)
        self.assertEqual({how["stdin"], how["stdout"], how["stderr"]}, {start.subprocess.DEVNULL})

    def test_the_watcher_is_no_part_of_the_terminal_herdr_was_opened_from(self):
        _, [(_, how)] = self.run_start({"USERPROFILE": "C:\\Users\\u", "HC_SESSION": "kept", "HC_SCOPE": "tab",
                                        "HC_TERMINAL_ID": "t9", "HC_TERMINAL_SOCKET": "pipe"})
        self.assertEqual(how["env"], {"USERPROFILE": "C:\\Users\\u", "HC_SESSION": "kept"})

    def test_nothing_starts_without_a_herdr_window(self):
        self.assertEqual(self.run_start({"USERPROFILE": "C:\\Users\\u"}, window=None), (1, []))

    def test_a_test_window_without_its_own_state_is_refused(self):
        test_window = {"USERPROFILE": "C:\\Users\\u", "HERDR_APP_HOME": "C:\\scratch\\app"}
        self.assertEqual(self.run_start(test_window), (1, []))
        own = {**test_window, "RESUME_STATE_FILE": "C:\\scratch\\state.json", "HC_SESSION": "scratch"}
        self.assertEqual(self.run_start(own)[0], 0)


if __name__ == "__main__":
    unittest.main()
