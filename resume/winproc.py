"""The few facts about Windows processes that resume needs, without third-party packages."""
import ctypes
from ctypes import wintypes as w

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
ntdll = ctypes.WinDLL("ntdll")
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

QUERY_LIMITED = 0x1000
SYNCHRONIZE = 0x00100000
STILL_ACTIVE = 259
PROCESS_COMMAND_LINE_INFORMATION = 60

kernel32.OpenProcess.restype = w.HANDLE
kernel32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel32.CloseHandle.argtypes = [w.HANDLE]
kernel32.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(w.FILETIME)] * 4
kernel32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
kernel32.CreateToolhelp32Snapshot.restype = w.HANDLE
ntdll.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG,
                                            ctypes.POINTER(w.ULONG)]
shell32.CommandLineToArgvW.restype = ctypes.POINTER(w.LPWSTR)
shell32.CommandLineToArgvW.argtypes = [w.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
kernel32.LocalFree.argtypes = [ctypes.c_void_p]
kernel32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
kernel32.WaitForSingleObject.restype = w.DWORD
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, w.BOOL, w.LPCWSTR]
kernel32.CreateMutexW.restype = w.HANDLE


class ProcessEntry(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t),
                ("module", w.DWORD), ("threads", w.DWORD), ("ppid", w.DWORD), ("priority", w.LONG),
                ("flags", w.DWORD), ("name", w.WCHAR * 260)]


class UnicodeString(ctypes.Structure):
    _fields_ = [("length", w.USHORT), ("maximum", w.USHORT), ("buffer", ctypes.c_void_p)]


def start_time(pid):
    """Creation FILETIME, the same number Claude writes as `procStart`. None if it can't be read."""
    handle = kernel32.OpenProcess(QUERY_LIMITED, False, pid)
    if not handle:
        return None
    try:
        code = w.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != STILL_ACTIVE:
            return None
        times = [w.FILETIME() for _ in range(4)]
        if not kernel32.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
            return None
        return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
    finally:
        kernel32.CloseHandle(handle)


def alive(pid, start):
    return start_time(pid) == start if start is not None else False


def _table():
    snapshot = kernel32.CreateToolhelp32Snapshot(2, 0)
    entry = ProcessEntry(dwSize=ctypes.sizeof(ProcessEntry))
    table = {}
    ok = kernel32.Process32FirstW(w.HANDLE(snapshot), ctypes.byref(entry))
    while ok:
        table[entry.pid] = (entry.ppid, entry.name.lower())
        ok = kernel32.Process32NextW(w.HANDLE(snapshot), ctypes.byref(entry))
    kernel32.CloseHandle(snapshot)
    return table


def tree():
    """(children by parent pid, exe name by pid)."""
    children, names = {}, {}
    for pid, (parent, name) in _table().items():
        children.setdefault(parent, []).append(pid)
        names[pid] = name
    return children, names


def processes():
    """[(pid, exe name), ...] of everything running."""
    return [(pid, name) for pid, (_, name) in _table().items()]


def ancestors(pid):
    """[(pid, exe name), ...] from `pid` itself upwards."""
    table, chain, seen = _table(), [], set()
    while pid in table and pid not in seen:
        seen.add(pid)
        parent, name = table[pid]
        chain.append((pid, name))
        pid = parent
    return chain


def find_ancestor(pid, name):
    return next((p for p, n in ancestors(pid) if n == name.lower()), None)


def command_line(pid):
    handle = kernel32.OpenProcess(QUERY_LIMITED, False, pid)
    if not handle:
        return []
    try:
        size = w.ULONG(0)
        ntdll.NtQueryInformationProcess(handle, PROCESS_COMMAND_LINE_INFORMATION, None, 0, ctypes.byref(size))
        buffer = ctypes.create_string_buffer(size.value)
        if ntdll.NtQueryInformationProcess(handle, PROCESS_COMMAND_LINE_INFORMATION, buffer, size.value,
                                           ctypes.byref(size)):
            return []
        text = UnicodeString.from_buffer(buffer)
        line = ctypes.wstring_at(text.buffer, text.length // 2)
    finally:
        kernel32.CloseHandle(handle)
    count = ctypes.c_int()
    argv = shell32.CommandLineToArgvW(line, ctypes.byref(count))
    try:
        return [argv[i] for i in range(count.value)]
    finally:
        kernel32.LocalFree(argv)


class Window:
    """A process to wait on: the Herdr window a watcher belongs to."""

    def __init__(self, pid):
        self.handle = kernel32.OpenProcess(SYNCHRONIZE, False, pid)

    def closed(self, seconds=0):
        """Wait up to `seconds` for it to end. True once it has, or if it was never there."""
        return not self.handle or kernel32.WaitForSingleObject(self.handle, int(seconds * 1000)) == 0


def own_mutex(name, seconds):
    """Hold a named mutex for as long as this process lives. False if another kept it for `seconds`."""
    mutex = kernel32.CreateMutexW(None, False, name)
    # 0: it is ours now. 0x80: its owner ended without letting go, so it is ours too.
    return bool(mutex) and kernel32.WaitForSingleObject(mutex, int(seconds * 1000)) in (0, 0x80)
