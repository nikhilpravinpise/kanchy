"""The log of agent sessions, shared by the hook, the launcher, the watcher and the agent window.

One JSON file: {"heartbeat": <last scan>, "sessions": {"<agent>:<session>": entry},
"views": {"<terminal>": what a Herdr tab shows (the watcher's)}}.
"""
import contextlib
import json
import msvcrt
import os
import time

GRACE = 45  # seconds a session may be unseen before the shutdown and still count as open then
FORGET_AFTER = 86400
IDLE_STATUSES = ("idle", "waiting")


def path():
    return os.environ.get("RESUME_STATE_FILE") or os.path.join(
        os.environ["LOCALAPPDATA"], "kanchy", "state.json")


@contextlib.contextmanager
def _lock():
    os.makedirs(os.path.dirname(path()), exist_ok=True)
    with open(path() + ".lock", "a+b") as handle:
        handle.seek(0)
        for attempt in range(600):
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if attempt == 599:
                    raise
                time.sleep(0.02)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def _read():
    try:
        with open(path(), encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except (ValueError, UnicodeDecodeError):
        os.replace(path(), f"{path()}.corrupt-{int(time.time())}")
        data = {}
    data.setdefault("heartbeat", None)
    data.setdefault("sessions", {})
    data.setdefault("views", {})
    return data


def load():
    with _lock():
        return _read()


def update(mutate):
    """Run `mutate(data)` and save the result, with no other writer in between."""
    with _lock():
        data = _read()
        mutate(data)
        temp = f"{path()}.tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1)
            f.flush()
            os.fsync(f.fileno())  # a dead battery must not leave an empty file behind
        os.replace(temp, path())
        return data


def key(entry):
    return f"{entry['agent']}:{entry['session']}"


def _put(sessions, entry):
    # /clear and /resume change the conversation inside one process: forget the previous one.
    if entry.get("pid") and entry.get("start"):
        for other, old in list(sessions.items()):
            if (old["agent"], old.get("pid"), old.get("start")) == (entry["agent"], entry["pid"], entry["start"]):
                del sessions[other]
    sessions[key(entry)] = entry


def record(entry):
    update(lambda data: _put(data["sessions"], entry))


def forget(agent, session):
    update(lambda data: data["sessions"].pop(f"{agent}:{session}", None))


def merge_scan(data, claude_files, now, alive):
    """Fold what is running right now into the log. `claude_files` are ~/.claude/sessions/*.json."""
    sessions = data["sessions"]
    for info in claude_files:
        pid, start = info.get("pid"), int(info.get("procStart") or 0)
        sid = info.get("sessionId")
        if not sid or not alive(pid, start):
            continue
        known = sessions.get(f"claude:{sid}")
        busy = info.get("status") not in IDLE_STATUSES
        if info.get("spare"):  # a prewarmed worker, not a chat
            continue
        if info.get("kind") == "bg" and info.get("jobId"):
            _put(sessions, {"agent": "claude", "session": sid, "cwd": info.get("cwd"), "argv": None, "pid": pid,
                            "start": start, "tab": False, "job": info["jobId"], "busy": busy, "seen": now})
        elif known:
            known.update(pid=pid, start=start, busy=busy, seen=now)
    for entry in sessions.values():
        if entry.get("pid") and alive(entry["pid"], entry.get("start")):
            entry["seen"] = now
    for name, entry in list(sessions.items()):
        if now - entry.get("seen", 0) > FORGET_AFTER:
            del sessions[name]
    data["heartbeat"] = now


def restore_plan(sessions, heartbeat, live):
    """What to reopen after a restart: [("tab" | "job", entry), ...].

    `heartbeat` is the last scan before the restart, `live` the conversation ids
    already running again.
    """
    if heartbeat is None:
        return []
    plan, taken = [], set(live)
    for entry in sorted(sessions.values(), key=lambda e: not e.get("tab")):
        if entry["session"] in taken or entry.get("seen", 0) < heartbeat - GRACE:
            continue
        if entry.get("tab"):
            plan.append(("tab", entry))
        elif entry.get("job") and entry.get("busy"):
            plan.append(("job", entry))
        else:
            continue
        taken.add(entry["session"])
    return plan
