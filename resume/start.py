"""Run by Herdr's session-keeper mod each time the window opens: start the watcher for it and return.

Herdr gives a mod's program ten minutes at most, so the watcher is started on its own.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import watch  # noqa: E402
import winproc  # noqa: E402

OF_A_TERMINAL = {"HC_TERMINAL_ID", "HC_TERMINAL_SOCKET", "HC_SCOPE"}


def test_window_without_its_own_state():
    """A window with another home must not read or rewrite the real record."""
    home = os.environ.get("HERDR_APP_HOME")
    usual = os.path.join(os.environ.get("USERPROFILE", ""), ".config", "herdr-app")
    if not home or os.path.normcase(os.path.abspath(home)) == os.path.normcase(os.path.abspath(usual)):
        return False
    return not (os.environ.get("RESUME_STATE_FILE") and os.environ.get("HC_SESSION"))


def main():
    window = winproc.find_ancestor(os.getpid(), "herdr-app.exe")
    if not window:
        watch.log("not started: no Herdr window asked for it")
        return 1
    if test_window_without_its_own_state():
        watch.log("not started: a window with its own home needs RESUME_STATE_FILE and HC_SESSION")
        return 1
    argv = [sys.executable, "-I", os.path.join(HERE, "watch.py"), "--window", str(window)]
    # Herdr may have been opened from one of its own terminals; the watcher belongs to none.
    env = {k: v for k, v in os.environ.items() if k.upper() not in OF_A_TERMINAL}
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    failure = None
    for breakaway in (subprocess.CREATE_BREAKAWAY_FROM_JOB, 0):
        try:
            subprocess.Popen(argv, env=env, creationflags=flags | breakaway, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return 0
        except OSError as error:
            failure = error
    watch.log(f"could not start the watcher: {failure!r}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
