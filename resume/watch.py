"""Started at login: put back what a restart closed, then keep noting what is on screen.

Herdr brings its own terminals back, and reruns what an agent registered. This covers the
rest: tabs showing a background Claude job or the agents view (no hook runs there), jobs
that were working, and tabs Windows killed before Herdr saved them. The only thing typed is
the command that reopens a view, into an empty shell. No agent is ever sent a message.
"""
import ctypes
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import state  # noqa: E402
import winproc  # noqa: E402

SCAN_SECONDS = 15
SETTLE_SECONDS = 60  # how long Herdr is given to bring its own terminals and chats back
POLL_SECONDS = 1
NO_WINDOW = subprocess.CREATE_NO_WINDOW
AGENT_EXES = ("claude.exe", "codex.exe", "opencode.exe", "agy.exe")


_last_log = None


def log(text):
    global _last_log
    if text == _last_log:  # a fault that repeats every scan is written once
        return
    _last_log = text
    folder = os.path.dirname(state.path())
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "watch.log"), "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%F %T')} {text}\n")


def claude_files():
    found = []
    for path in glob.glob(os.path.expanduser("~/.claude/sessions/*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                found.append(json.load(f))
        except (OSError, ValueError):
            pass
    return found


def agent_command_lines():
    table = winproc.processes()
    return [winproc.command_line(pid) for pid, name in table if name in AGENT_EXES]


def live_sessions(data, files, command_lines, wanted, alive=winproc.alive):
    """Conversation ids that are already running again."""
    live = {f["sessionId"] for f in files
            if f.get("sessionId") and alive(f.get("pid"), int(f.get("procStart") or 0))}
    live |= {e["session"] for e in data["sessions"].values() if e.get("pid") and alive(e["pid"], e.get("start"))}
    words = {word for line in command_lines for word in line}
    live |= {sid for sid in wanted if sid in words}
    return live


def job_names(files, alive=winproc.alive):
    """{job id: name} of the background chats whose process is running."""
    return {f["jobId"]: f.get("name") for f in files
            if f.get("kind") == "bg" and f.get("jobId") and not f.get("spare")
            and alive(f.get("pid"), int(f.get("procStart") or 0))}


def shown(title, jobs):
    """("job", id) or ("agents", None) for a Claude tab's title; None if it can't be told."""
    title = re.sub(r"^[^\w/(\[]+", "", title or "").strip()
    if title.endswith("claude agents"):
        return "agents", None
    matches = [job for job, name in jobs.items() if name and name == title]
    return ("job", matches[0]) if len(matches) == 1 else None


def inside(shell, children, names, command_line, interactive):
    """What a terminal is running: "chat" (a Claude session of its own), "front-end"
    (attach or agents view), "busy" (something else) or "bare" (just the shell)."""
    found, queue = "bare", list(children.get(shell, []))
    # scoop's pwsh.exe only runs the real one as its child: that child is still the shell.
    if "\\scoop\\shims\\" in str((command_line(shell) or [""])[0]).replace("/", "\\").lower():
        for copy in [c for c in queue if names.get(c) == names.get(shell)]:
            queue.remove(copy)
            queue.extend(children.get(copy, []))
    while queue:
        pid = queue.pop()
        if names.get(pid) in ("conhost.exe", "openconsole.exe"):
            continue
        if names.get(pid) == "claude.exe":
            if pid in interactive:
                return "chat"
            words = command_line(pid) or []
            if "daemon" in words[1:3] or "--bg-pty-host" in words:
                continue  # the background service lives under whoever started it first
            found = "front-end"
        elif found == "bare":
            found = "busy"
        queue.extend(children.get(pid, []))
    return found


def merge_views(views, found, now):
    """`found` maps each terminal with a Claude front-end to (show, job, cwd), or None if unclear."""
    for terminal, what in found.items():
        if what:
            views[terminal] = {"show": what[0], "job": what[1], "cwd": what[2], "seen": now}
        elif terminal in views:
            views[terminal]["seen"] = now
    for terminal in [t for t, v in views.items() if now - v["seen"] > state.FORGET_AFTER]:
        del views[terminal]


def _recent(items, heartbeat):
    return [i for i in items if i.get("seen", 0) >= heartbeat - state.GRACE]


def jobs_to_stop(data, heartbeat, running):
    """Dead jobs that would carry on by themselves if merely attached to."""
    jobs = [e["job"] for e in _recent(data["sessions"].values(), heartbeat) if e.get("job") and e.get("busy")]
    jobs += [v["job"] for v in _recent(data["views"].values(), heartbeat) if v["job"]]
    return sorted(set(jobs) - set(running))


def _view_argv(view):
    return ["claude", "attach", view["job"]] if view["show"] == "job" else ["claude", "agents"]


def unsafe_jobs(data, heartbeat, failed):
    """Jobs that did not stop and are not known to be idle: attaching could set them working again."""
    idle = {e["job"] for e in _recent(data["sessions"].values(), heartbeat) if e.get("job") and not e.get("busy")}
    return set(failed) - idle


def reopen_actions(views, plan, terminals, shown_jobs, unsafe=frozenset(), listed=False):
    """[("type", terminal, command) | ("tab", folder, argv), ...].

    A job in `unsafe` gets the agents view, which lists it, in place of `claude attach`.

    `views` are the tabs seen before the restart, `plan` is state.restore_plan's answer,
    `terminals` maps each live terminal to what inside() says, `shown_jobs` are open again and
    `listed` says an agents view has been opened already.
    """
    actions, done = [], set(shown_jobs)
    for terminal, view in views.items():
        if view["job"] in done:
            continue
        kind = terminals.get(terminal)
        argv = ["claude", "agents"] if view["job"] in unsafe else _view_argv(view)
        if kind == "bare":
            actions.append(("type", terminal, " ".join(argv)))
        elif kind is None:
            actions.append(("tab", view["cwd"], argv))
        else:
            continue
        listed = listed or argv == ["claude", "agents"]
        if view["job"]:
            done.add(view["job"])
    for kind, entry in plan:
        if kind == "tab":
            actions.append(("tab", entry["cwd"], entry["argv"]))
        elif entry["job"] not in done:
            done.add(entry["job"])
            if entry["job"] not in unsafe:
                actions.append(("tab", entry["cwd"], ["claude", "attach", entry["job"]]))
            elif not listed:
                listed = True
                actions.append(("tab", entry["cwd"], ["claude", "agents"]))
    return actions


def _run(command, timeout=60):
    """Never raises: a slow or missing program fails its own step, not the whole restore."""
    exe = shutil.which(command[0]) or command[0]
    try:
        return subprocess.run([exe, *command[1:]], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=timeout, creationflags=NO_WINDOW)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 1, "", repr(error))


def _wait_for_window(seconds=90):
    if _run(["herdr-app", "status"]).returncode:
        try:
            subprocess.Popen([shutil.which("herdr-app") or "herdr-app"], creationflags=subprocess.DETACHED_PROCESS)
        except OSError as error:
            log(f"could not start herdr-app: {error!r}")
    deadline = time.time() + seconds
    while time.time() < deadline:
        if not _run(["herdr-app", "status"]).returncode:
            return True
        time.sleep(2)
    return False


def engine_running():
    return any(name == "herdr-core.exe" for _, name in winproc.processes())


def terminals(files):
    """{address: (inside, title, cwd)} of every live terminal. Never starts an engine."""
    if not engine_running():
        return {}
    listed = _run(["hc", "ls", "--all", "--json"])
    if listed.returncode:
        return {}
    children, names = winproc.tree()
    interactive = {f.get("pid") for f in files if f.get("kind") == "interactive"}
    found = {}
    for terminal in json.loads(listed.stdout)["terminals"]:
        if terminal.get("state") != "live":
            continue
        got = _run(["hc", "get", terminal["address"], "--json"])
        if got.returncode:
            continue
        info = json.loads(got.stdout)
        kind = inside(info.get("pid"), children, names, winproc.command_line, interactive)
        found[terminal["address"]] = (kind, info.get("title"), info.get("cwd"))
    return found


def _open_tab(folder, argv):
    if not folder or not os.path.isdir(folder):  # a removed worktree
        folder = os.path.expanduser("~")
    result = _run(["herdr-app", "do", "tab.new", json.dumps({"folder": folder, "argv": argv, "focus": False})])
    if "space.new" in result.stdout + result.stderr:  # a window with no space yet
        result = _run(["herdr-app", "do", "space.new", json.dumps({"folder": folder, "argv": argv, "focus": False})])
    return result


def _stop_jobs(jobs):
    """Stop each job; return the ones that did not stop. An already stopped job counts as stopped."""
    failed = set()
    for job in jobs:
        result = _run(["claude", "stop", job])
        log(f"stop {job} -> {result.returncode} {(result.stdout + result.stderr).strip()[:200]}")
        if result.returncode:
            failed.add(job)
    return failed


def _at_prompt(terminal, screens):
    """True once a terminal shows something that held still since the last look: a shell waiting
    for a command. A blank or changing screen is still starting up."""
    got = _run(["hc", "read", "--lines", "0", terminal])
    text = "" if got.returncode else got.stdout.strip()
    held = bool(text) and screens.get(terminal) == text
    screens[terminal] = text
    return held


def _reopen(action, where, what):
    result = _run(["hc", "send", where, what]) if action == "type" else _open_tab(where, what)
    log(f"reopen {action} {where} {what} -> {result.returncode} {(result.stdout + result.stderr).strip()[:200]}")


def bring_back(before, views, unsafe):
    """Put each view back the moment its shell is ready, so the open window is not left empty.

    What has no terminal to go into waits: Herdr may still be bringing the terminal or the chat
    back itself, and opening it early would show it twice.
    """
    heartbeat = before["heartbeat"]
    wanted = [e["session"] for e in before["sessions"].values()]
    jobs = {e["job"] for e in before["sessions"].values() if e.get("job")} | {v["job"] for v in views.values()}
    pending, done, listed, screens = dict(views), set(), False, {}
    deadline = time.monotonic() + SETTLE_SECONDS
    while True:
        files, lines = claude_files(), agent_command_lines()
        done |= jobs & {word for line in lines for word in line}
        now_inside = {address: what[0] for address, what in terminals(files).items()}
        ready = {t: v for t, v in pending.items() if now_inside.get(t) == "bare" and _at_prompt(t, screens)}
        for action, terminal, command in reopen_actions(ready, [], now_inside, done, unsafe):
            job = pending.pop(terminal)["job"]  # typed once: it looks empty until Claude is up
            _reopen(action, terminal, command)
            listed = listed or command == "claude agents"
            if job:
                done.add(job)
        pending = {t: v for t, v in pending.items() if v["job"] not in done}
        live = live_sessions(state.load(), files, lines, wanted)
        plan = state.restore_plan(before["sessions"], heartbeat, live)
        if time.monotonic() >= deadline or not (pending or reopen_actions({}, plan, now_inside, done, unsafe, listed)):
            break
        time.sleep(POLL_SECONDS)
    rest = reopen_actions(pending, plan, now_inside, done, unsafe, listed)
    if any(action == "tab" for action, _, _ in rest):
        _wait_for_window()  # a tab needs the window, which may have been closed meanwhile
    for action in rest:
        _reopen(*action)


def restore():
    before = state.load()
    heartbeat = before["heartbeat"]
    if heartbeat is None:
        return
    views = {t: v for t, v in before["views"].items() if v["seen"] >= heartbeat - state.GRACE}
    if not views and not state.restore_plan(before["sessions"], heartbeat, set()):
        return
    # Before anything can attach to them.
    failed = _stop_jobs(jobs_to_stop(before, heartbeat, job_names(claude_files())))
    if not _wait_for_window():
        log("the Herdr window did not open; nothing was reopened")
        return
    log("the Herdr window is open")
    bring_back(before, views, unsafe_jobs(before, heartbeat, failed))


def scan():
    files, now = claude_files(), time.time()
    jobs = job_names(files)
    found = {}
    for address, (kind, title, cwd) in terminals(files).items():
        if kind == "front-end":
            what = shown(title, jobs)
            found[address] = (*what, cwd) if what else None

    def fold(data):
        state.merge_scan(data, files, now, winproc.alive)
        merge_views(data["views"], found, now)

    state.update(fold)


def logon_time():
    """When the desktop of this login appeared: the oldest running explorer.exe."""
    starts = [winproc.start_time(pid) for pid, name in winproc.processes() if name == "explorer.exe"]
    starts = [s for s in starts if s]
    return min(starts) / 1e7 - 11644473600 if starts else time.time()


def main():
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\kanchy-watch")
    if not mutex or ctypes.windll.kernel32.GetLastError() == 183:  # already running
        return
    try:
        heartbeat = state.load()["heartbeat"]
        # Restarted by hand in the same login, nothing was closed: leave the screen alone.
        if heartbeat and heartbeat < logon_time():
            restore()
    except Exception as error:
        log(f"restore failed: {error!r}")
    while True:
        try:
            # While Windows shuts down, agents die one by one: keep the last full picture.
            if not ctypes.windll.user32.GetSystemMetrics(0x2000):
                scan()
        except Exception as error:
            log(f"scan failed: {error!r}")
        time.sleep(SCAN_SECONDS)


if __name__ == "__main__":
    main()
