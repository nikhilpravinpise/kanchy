"""Claude Code SessionStart hook: tell Herdr how to reopen this conversation after a restart.

Runs for every Claude session; acts only for an interactive one inside a Herdr terminal.
It registers `claude --resume <id>`, which shows the chat and sends nothing.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import claude_args  # noqa: E402
import report  # noqa: E402
import state  # noqa: E402
import winproc  # noqa: E402


def session_kind(pid, root=os.path.expanduser("~/.claude/sessions")):
    """"interactive" or "bg", from the record Claude keeps for each of its processes."""
    try:
        with open(os.path.join(root, f"{pid}.json"), encoding="utf-8") as f:
            return json.load(f).get("kind")
    except (OSError, ValueError):
        return None


def handle(data, env, claude_pid, cmdline, kind, send=report.send):
    token, sid = env.get("OSC7577_TOKEN"), data.get("session_id")
    if not token or not sid or not claude_pid or data.get("agent_id"):
        return
    background = kind == "bg" or (kind is None and env.get("CLAUDE_JOB_DIR"))
    if background or claude_args.is_one_shot(cmdline):
        return
    cwd = data.get("cwd") or os.getcwd()
    argv = claude_args.resume_argv(cmdline, sid, data.get("permission_mode"))
    try:
        sequence = report.sequence(claude_pid, argv, cwd, token)
    except ValueError:  # too many or too long launch flags: keep just the conversation
        argv = ["claude", "--resume", sid]
        sequence = report.sequence(claude_pid, argv, cwd, token)
    send(claude_pid, sequence)
    state.record({"agent": "claude", "session": sid, "cwd": cwd, "argv": argv, "pid": claude_pid,
                  "start": winproc.start_time(claude_pid), "tab": True, "job": None, "busy": False,
                  "seen": time.time()})


def main():
    data = json.load(sys.stdin.buffer)
    pid = winproc.find_ancestor(os.getpid(), "claude.exe")
    if pid:
        handle(data, dict(os.environ), pid, winproc.command_line(pid), session_kind(pid))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # a resume hook must never get in the way of a session
        log = os.path.join(os.path.dirname(state.path()), "errors.log")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%F %T')} claude_hook: {error!r}\n")
