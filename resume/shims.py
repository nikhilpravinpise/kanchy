"""Make codex.exe, opencode.exe and agy.exe that start the agent through launcher.py.

A PowerShell function would rewrite the words typed (`--`, `a,b`, `-x:y`) and report every run as
successful, so these are real programs: copies of scoop's shim.exe, each with its `.shim` file.

Usage: python -I shims.py   (writes ..\\bin; run again if Python or this folder moves)
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
AGENTS = ("codex", "opencode", "agy")


def shim_exe():
    path = os.path.join(os.environ.get("SCOOP") or os.path.expanduser("~/scoop"),
                        "apps", "scoop", "current", "supporting", "shims", "kiennq", "shim.exe")
    return path if os.path.exists(path) else None


def make(folder, python=sys.executable, launcher=os.path.join(HERE, "launcher.py")):
    source = shim_exe()
    if not source:
        raise FileNotFoundError("scoop's shim.exe is missing")
    os.makedirs(folder, exist_ok=True)
    for agent in AGENTS:
        shutil.copyfile(source, os.path.join(folder, f"{agent}.exe"))
        with open(os.path.join(folder, f"{agent}.shim"), "w", encoding="utf-8", newline="\r\n") as f:
            f.write(f'path = "{python}"\nargs = -I "{launcher}" {agent}\n')


if __name__ == "__main__":
    make(os.path.normpath(os.path.join(HERE, "..", "bin")))
