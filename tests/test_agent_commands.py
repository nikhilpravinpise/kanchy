"""`codex`, `opencode` and `agy` inside Herdr must behave exactly like the programs themselves."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
RESUME = os.path.join(HERE, "..", "resume")
sys.path.insert(0, RESUME)

import launcher  # noqa: E402
import shims  # noqa: E402

PWSH = shutil.which("pwsh")
ECHO = """import json, os, sys
piped = sys.stdin.read() if os.environ.get("ECHO_STDIN") else ""
print(json.dumps([sys.argv[1:], piped]))
sys.exit(int(os.environ.get("ECHO_EXIT", "0")))
"""


@unittest.skipUnless(PWSH and shims.shim_exe(), "needs PowerShell 7 and scoop's shim.exe")
class TypedInAHerdrShell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.echo = os.path.join(cls.folder.name, "echo launcher.py")  # a space in the path on purpose
        with open(cls.echo, "w", encoding="utf-8") as f:
            f.write(ECHO)
        cls.bin = os.path.join(cls.folder.name, "bin")
        shims.make(cls.bin, sys.executable, cls.echo)

    def shell(self, script, bin=None, token="t", **env):
        profile = os.path.join(RESUME, "agents.ps1")
        full = f". '{profile}' -Bin '{bin or self.bin}'\n{script}"
        environment = {**os.environ, "OSC7577_TOKEN": token, **env}
        if not token:
            del environment["OSC7577_TOKEN"]
        done = subprocess.run([PWSH, "-NoProfile", "-Command", full], env=environment, capture_output=True,
                              text=True, encoding="utf-8", timeout=60)
        self.assertEqual(done.stderr, "")
        return done.stdout.strip().splitlines()

    def test_every_word_arrives_as_typed(self):
        # The measure is PowerShell calling the program itself, quirks included.
        for typed in ("""exec -- --not-a-flag a,b""", """exec -x:y -c:'q r' '' 'fix the bug' '{"a":1}'"""):
            through, direct = self.shell(f"codex {typed}\n& '{sys.executable}' -I '{self.echo}' codex {typed}")
            self.assertEqual(through, direct, typed)
            self.assertIn("--" if "--" in typed else "-x:y", json.loads(through)[0])

    def test_a_failed_run_counts_as_failed(self):
        lines = self.shell("opencode run x > $null && 'ran the next command' || 'stopped'\n"
                           "agy x > $null; \"$LASTEXITCODE $?\"", ECHO_EXIT="3")
        self.assertEqual(lines, ["stopped", "3 False"])

    def test_piped_text_reaches_the_agent(self):
        received = json.loads(self.shell("'one', 'two' | codex exec -", ECHO_STDIN="1")[-1])
        self.assertEqual(received, [["codex", "exec", "-"], "one\ntwo\n"])

    def test_outside_herdr_the_real_program_is_used(self):
        self.assertEqual(self.shell("(Get-Alias codex -ErrorAction Ignore).Count", token=""), ["0"])

    def test_a_moved_python_leaves_the_real_program(self):
        stale = os.path.join(self.folder.name, "stale")
        shims.make(stale, os.path.join(self.folder.name, "gone", "python.exe"), self.echo)
        self.assertEqual(self.shell("(Get-Alias codex -ErrorAction Ignore).Count", bin=stale), ["0"])


class OneOffCommands(unittest.TestCase):
    def test_commands_that_are_no_chat_go_straight_through(self):
        for agent, words in (("codex", ["queue", "archive", "delete", "unarchive", "migrate-rollouts",
                                        "migrate-nfs-db", "exec-server"]),
                             ("opencode", ["update", "reload", "machine", "pair"])):
            for word in words:
                self.assertFalse(launcher.is_interactive(agent, [word]), f"{agent} {word}")

    def test_ctrl_c_is_left_to_the_program(self):
        # Python's own handler would kill the program a quarter second after Ctrl+C.
        seen = []
        before = signal.getsignal(signal.SIGINT)
        self.addCleanup(signal.signal, signal.SIGINT, before)
        self.addCleanup(signal.signal, signal.SIGBREAK, signal.getsignal(signal.SIGBREAK))
        with mock.patch.object(launcher.shutil, "which", return_value="codex.exe"), \
                mock.patch.object(launcher.subprocess, "call",
                                  side_effect=lambda *a, **k: seen.append(signal.getsignal(signal.SIGINT)) or 0):
            launcher.run("codex", ["exec", "x"])
        self.assertNotEqual(seen, [signal.default_int_handler])


if __name__ == "__main__":
    unittest.main()
