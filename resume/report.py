"""OSC 7577: tell herdr-core which command brings the program in this terminal back.

Format and limits follow herdr-core's crates/herdr-core/src/resume/protocol.rs.
"""
import base64
import ctypes
import hashlib
import os
import time

LIMIT = 8192  # herdr-core drops longer sequences


def _b64(text):
    return base64.b64encode(text.encode()).decode()


def _signed(body, token):
    mac = hashlib.sha256(f"{body}:{token}".encode()).hexdigest()
    sequence = f"\x1b]7577;{body}:mac={mac}\x1b\\"
    if len(sequence) > LIMIT:
        raise ValueError("resume command too long for herdr-core")
    return sequence


def sequence(pid, argv, cwd, token, now=None):
    """`pid` must be the agent (or its launcher): the record dies with that process."""
    body = f"pid={pid}:time={int(now or time.time())}:argv={','.join(_b64(a) for a in argv)}"
    if cwd:
        body += f":cwd={_b64(cwd)}"
    return _signed(body, token)


def clear(pid, token, now=None):
    return _signed(f"pid={pid}:time={int(now or time.time())}:clear=1", token)


def send(pid, text):
    """Write `text` to the console `pid` runs in.

    Agent hooks have no console of their own (or a hidden one), so attach to the
    agent's. The launcher passes its own pid and already is in the right console.
    """
    kernel32 = ctypes.windll.kernel32
    if pid != os.getpid():
        kernel32.FreeConsole()
        if not kernel32.AttachConsole(pid):
            raise OSError("could not attach to the agent's console")
    import msvcrt

    with open("CONOUT$", "w", encoding="utf-8") as console:
        handle = msvcrt.get_osfhandle(console.fileno())
        mode = ctypes.c_uint32()
        kernel32.GetConsoleMode(handle, ctypes.byref(mode))
        kernel32.SetConsoleMode(handle, mode.value | 0x4)  # virtual terminal processing
        console.write(text)
