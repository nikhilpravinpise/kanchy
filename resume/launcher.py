"""Run Codex, OpenCode or Antigravity so that Herdr can reopen the same chat after a restart.

These agents hide Herdr's restart token from their own hooks and plugins (or have none that
report), so this small parent process holds the token, watches which conversation the agent
is in, and registers the command that reopens it. Reopening only shows the chat.

Usage: python -I launcher.py <codex|opencode|agy> [agent args...]
"""
import ctypes
import glob
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import report  # noqa: E402
import state  # noqa: E402
import winproc  # noqa: E402

PASS_THROUGH = {
    "codex": {"exec", "e", "review", "login", "logout", "mcp", "plugin", "app-server", "remote-control", "app",
              "completion", "update", "doctor", "sandbox", "debug", "apply", "cloud", "features", "help",
              "agents", "mcp-server", "proto", "queue", "archive", "delete", "unarchive", "migrate-rollouts",
              "migrate-nfs-db", "exec-server"},
    "opencode": {"run", "serve", "web", "acp", "auth", "models", "upgrade", "uninstall", "agent", "mcp", "export",
                 "import", "stats", "session", "github", "pr", "debug", "api", "service", "plugin", "mini", "update",
                 "reload", "machine", "pair"},
    "agy": {"agent", "agents", "changelog", "help", "install", "mcp", "models", "plugin", "plugins", "update",
            "usage", "acp", "conversations", "mic-serve", "remote-control"},
}
ONE_SHOT = {"-h", "--help", "-V", "--version", "-v", "-p", "--print", "--prompt"}
# Flags worth repeating when the chat is reopened: name -> takes a value.
KEEP = {
    "codex": {"--no-daemon": False, "--full-auto": False, "--yolo": False, "--search": False, "--oss": False,
              "--no-alt-screen": False, "--dangerously-bypass-approvals-and-sandbox": False, "-m": True,
              "--model": True, "-c": True, "--config": True, "-p": True, "--profile": True, "-s": True,
              "--sandbox": True, "-a": True, "--ask-for-approval": True, "-C": True, "--cd": True, "--add-dir": True},
    "opencode": {"--standalone": False, "-m": True, "--model": True, "--agent": True},
    "agy": {"--dangerously-skip-permissions": False, "--sandbox": False, "--model": True, "--effort": True,
            "--mode": True, "--add-dir": True, "--agent": True, "--project": True},
}
SESSION_FLAGS = {"opencode": ("-s", "--session"), "agy": ("--conversation", "--resume", "-r")}
CONTINUE_FLAGS = {"opencode": ("-c", "--continue"), "agy": ("-c", "--continue")}
# Codex records of runs that are no terminal chat: `codex exec` and the editor extension.
NOT_A_CHAT = {"codex_exec", "codex_vscode"}


def _split(agent, args):
    """(kept flags, the other words) of an agent command line."""
    kept, words, i = [], [], 0
    while i < len(args):
        name, has_value, _ = args[i].partition("=")
        if name in KEEP[agent]:
            kept.append(args[i])
            if KEEP[agent][name] and not has_value and i + 1 < len(args):
                i += 1
                kept.append(args[i])
        else:
            words.append(args[i])
        i += 1
    return kept, words


def is_interactive(agent, args):
    _, words = _split(agent, args)
    if any(w.partition("=")[0] in ONE_SHOT for w in words):
        return False
    return not (words and words[0] in PASS_THROUGH[agent])


def given_session(agent, args):
    _, words = _split(agent, args)
    if agent == "codex":
        if len(words) > 1 and words[0] == "resume" and not words[1].startswith("-"):
            return words[1]
        return None
    for i, word in enumerate(words):
        name, has_value, value = word.partition("=")
        if name in SESSION_FLAGS[agent]:
            if has_value:
                return value
            return words[i + 1] if i + 1 < len(words) else None
    return None


def _continue_words(agent, args):
    """"Carry on with the last chat", for the time before we know which chat that is."""
    _, words = _split(agent, args)
    if agent == "codex":
        if words[:1] != ["resume"]:
            return []
        return ["resume", "--last"] if "--last" in words else ["resume"]
    return ["--continue"] if any(w in CONTINUE_FLAGS[agent] for w in words) else []


def resume_args(agent, args, session):
    kept, _ = _split(agent, args)
    kept = [a for a in kept if a.isprintable()]
    if not session:
        return _continue_words(agent, args) + kept
    head = {"codex": ["resume", session], "opencode": ["--session", session], "agy": ["--conversation", session]}
    return head[agent] + kept


def _same_folder(a, b):
    return os.path.normcase(os.path.normpath(a or "")) == os.path.normcase(os.path.normpath(b))


def new_sessions(agent, cwd, since, home=None, touched=False):
    """Ids of chats in `cwd` started after `since` (with `touched`: written to), oldest first."""
    home = home or os.path.expanduser("~")
    found = []
    if agent == "codex":
        for path in glob.glob(os.path.join(home, ".codex", "sessions", "*", "*", "*", "rollout-*.jsonl")):
            created = os.path.getmtime(path) if touched else os.path.getctime(path)
            if created < since:
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    meta = json.loads(f.readline()).get("payload", {})
            except (OSError, ValueError):
                continue
            if (_same_folder(meta.get("cwd"), cwd) and meta.get("thread_source", "user") == "user"
                    and meta.get("originator") not in NOT_A_CHAT and meta.get("source") != "exec"):
                found.append((created, meta.get("id")))
    elif agent == "opencode":
        path = os.path.join(home, ".local", "share", "opencode", "opencode.db")
        if os.path.exists(path):
            db = sqlite3.connect(f"file:{path.replace(os.sep, '/')}?mode=ro", uri=True, timeout=2)
            try:
                column = "time_updated" if touched else "time_created"
                # A headless `opencode run` records no agent; a chat always has one.
                rows = db.execute(f"select {column}, id, directory from session_v2 where parent_id is null "
                                  f"and agent is not null and {column} >= ?", (int(since * 1000),)).fetchall()
            finally:
                db.close()
            found = [(created, sid) for created, sid, folder in rows if _same_folder(folder, cwd)]
    else:
        path = os.path.join(home, ".gemini", "antigravity-cli", "history.jsonl")
        if os.path.exists(path):
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    try:
                        item = json.loads(line)
                    except ValueError:
                        continue
                    sid = item.get("conversationId")
                    if sid and item.get("timestamp", 0) >= since * 1000 and _same_folder(item.get("workspace"), cwd):
                        found.append((item["timestamp"], sid))
    ordered = []
    for _, sid in sorted(found):
        if sid and sid not in ordered:
            ordered.append(sid)
    return ordered


def _current_session(agent, cwd, since, current, home=None):
    """The conversation this launcher's agent is in now."""
    others = [e for e in state.load()["sessions"].values()
              if e["agent"] == agent and e.get("pid") != os.getpid() and winproc.alive(e.get("pid"), e.get("start"))]
    claimed = {e["session"] for e in others}
    found = [s for s in new_sessions(agent, cwd, since, home) if s not in claimed]
    if not found and not current:  # an old chat reopened from inside the agent
        found = [s for s in new_sessions(agent, cwd, since, home, touched=True) if s not in claimed]
    if not found:
        return current
    # With a second copy running in this folder we can't tell whose newer chat it is: keep ours.
    if current and any(_same_folder(e.get("cwd"), cwd) for e in others):
        return current
    return found[-1]


def quit_by_person(code, shutting_down):
    """False when the agent died because Windows was closing, so the record must stay."""
    return not shutting_down and code & 0xFFFFFFFF not in (0xC000013A, 0x40010004)


def _shutting_down():
    return ctypes.windll.user32.GetSystemMetrics(0x2000) != 0


def run(agent, args):
    real = shutil.which(agent)
    if not real:
        print(f"{agent} is not installed", file=sys.stderr)
        return 127
    env = dict(os.environ)
    token = env.pop("OSC7577_TOKEN", None)
    # Ctrl+C belongs to the agent: Python's own handler would kill it a quarter second later.
    for name in ("SIGINT", "SIGBREAK"):
        signal.signal(getattr(signal, name), lambda *_: None)
    if not token or not is_interactive(agent, args):
        return subprocess.call([real, *args])

    cwd, started, me = os.getcwd(), time.time(), os.getpid()
    child = subprocess.Popen([real, *args], env=env)
    session, registered = given_session(agent, args), False
    try:
        while True:
            found = _current_session(agent, cwd, started - 2, session)
            if not registered or found != session:
                session, registered = found, True
                _register(agent, args, session, cwd, me, token)
            try:
                return child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                pass
    finally:
        code = child.poll()
        if code is not None and quit_by_person(code, _shutting_down()):
            report.send(me, report.clear(me, token))
            if session:
                state.forget(agent, session)


def _register(agent, args, session, cwd, pid, token):
    argv = [sys.executable, "-I", os.path.abspath(__file__), agent, *resume_args(agent, args, session)]
    try:
        report.send(pid, report.sequence(pid, argv, cwd, token))
    except ValueError:
        argv = [sys.executable, "-I", os.path.abspath(__file__), agent, *resume_args(agent, [], session)]
        report.send(pid, report.sequence(pid, argv, cwd, token))
    if session:
        state.record({"agent": agent, "session": session, "cwd": cwd, "argv": argv, "pid": pid,
                      "start": winproc.start_time(pid), "tab": True, "job": None, "busy": False, "seen": time.time()})


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in PASS_THROUGH:
        sys.exit("usage: launcher.py <codex|opencode|agy> [args...]")
    sys.exit(run(sys.argv[1], sys.argv[2:]))
