import os
import subprocess
import sys
import unittest
import uuid

import helpers  # noqa: F401
import winproc


class RealProcesses(unittest.TestCase):
    def setUp(self):
        self.child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "two words"],
                                      stdout=subprocess.DEVNULL)
        self.addCleanup(self.child.wait)
        self.addCleanup(self.child.kill)

    def test_reads_another_process_command_line(self):
        self.assertEqual(winproc.command_line(self.child.pid)[1:], ["-c", "import time; time.sleep(30)", "two words"])

    def test_a_pid_is_alive_only_with_its_own_start_time(self):
        start = winproc.start_time(self.child.pid)
        self.assertTrue(winproc.alive(self.child.pid, start))
        self.assertFalse(winproc.alive(self.child.pid, start + 1))
        self.child.kill()
        self.child.wait()
        self.assertFalse(winproc.alive(self.child.pid, start))

    def test_waiting_for_a_process_ends_when_it_does(self):
        waiting = winproc.Window(self.child.pid)
        self.assertFalse(waiting.closed())
        self.child.kill()
        self.assertTrue(waiting.closed(10))
        self.assertTrue(winproc.Window(0).closed())  # no such process

    def test_a_second_watcher_waits_until_the_first_is_gone(self):
        name = f"Local\\kanchy-test-{uuid.uuid4().hex}"
        code = ("import sys, time; sys.path.insert(0, sys.argv[1]); import winproc; "
                "print(winproc.own_mutex(sys.argv[2], 0), flush=True); time.sleep(2)")
        first = subprocess.Popen([sys.executable, "-I", "-c", code, os.path.dirname(winproc.__file__), name],
                                 stdout=subprocess.PIPE, text=True)
        self.addCleanup(first.stdout.close)
        self.addCleanup(first.wait)
        self.assertEqual(first.stdout.readline().strip(), "True")
        self.assertFalse(winproc.own_mutex(name, 0))
        self.assertTrue(winproc.own_mutex(name, 20))

    def test_walks_up_to_the_parent(self):
        chain = winproc.ancestors(self.child.pid)
        self.assertIn(os.getpid(), [pid for pid, _ in chain])
        self.assertEqual(winproc.find_ancestor(self.child.pid, "python.exe"), self.child.pid)
        self.assertIsNone(winproc.find_ancestor(self.child.pid, "no-such.exe"))


if __name__ == "__main__":
    unittest.main()
