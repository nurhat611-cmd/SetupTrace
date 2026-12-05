"""Win32 observers; no elevation, drivers, installation, or sandboxing."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import struct
import subprocess
import threading
import time

K = C.WinDLL("kernel32", use_last_error=True)
INVALID_HANDLE = C.c_void_p(-1).value


def api(name, result, *args):
    f = getattr(K, name)
    f.restype, f.argtypes = result, args
    return f


class ProcessEntry(C.Structure):
    _fields_ = [("size", W.DWORD), ("usage", W.DWORD), ("pid", W.DWORD),
                ("heap", C.c_size_t), ("module", W.DWORD), ("threads", W.DWORD),
                ("parent", W.DWORD), ("priority", W.LONG), ("flags", W.DWORD),
                ("exe", W.WCHAR * 260)]


class Overlapped(C.Structure):
    _fields_ = [("internal", C.c_size_t), ("internal_high", C.c_size_t),
                ("offset", W.DWORD), ("offset_high", W.DWORD), ("event", W.HANDLE)]


snapshot = api("CreateToolhelp32Snapshot", W.HANDLE, W.DWORD, W.DWORD)
first = api("Process32FirstW", W.BOOL, W.HANDLE, C.POINTER(ProcessEntry))
next_process = api("Process32NextW", W.BOOL, W.HANDLE, C.POINTER(ProcessEntry))
close = api("CloseHandle", W.BOOL, W.HANDLE)
open_process = api("OpenProcess", W.HANDLE, W.DWORD, W.BOOL, W.DWORD)
query_image = api("QueryFullProcessImageNameW", W.BOOL, W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD))
system_directory = api("GetSystemDirectoryW", W.UINT, W.LPWSTR, W.UINT)
open_directory = api("CreateFileW", W.HANDLE, W.LPCWSTR, W.DWORD, W.DWORD, C.c_void_p,
                     W.DWORD, W.DWORD, W.HANDLE)
make_event = api("CreateEventW", W.HANDLE, C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR)
reset_event = api("ResetEvent", W.BOOL, W.HANDLE)
wait = api("WaitForSingleObject", W.DWORD, W.HANDLE, W.DWORD)
read_changes = api("ReadDirectoryChangesW", W.BOOL, W.HANDLE, C.c_void_p, W.DWORD,
                   W.BOOL, W.DWORD, C.POINTER(W.DWORD), C.POINTER(Overlapped), C.c_void_p)
result = api("GetOverlappedResult", W.BOOL, W.HANDLE, C.POINTER(Overlapped),
             C.POINTER(W.DWORD), W.BOOL)
cancel = api("CancelIoEx", W.BOOL, W.HANDLE, C.POINTER(Overlapped))


def process_table():
    handle = snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if handle == INVALID_HANDLE:
        raise C.WinError(C.get_last_error())
    entry = ProcessEntry()
    entry.size = C.sizeof(entry)
    try:
        if not first(handle, C.byref(entry)):
            raise C.WinError(C.get_last_error())
        rows = {}
        while True:
            rows[entry.pid] = (entry.parent, entry.exe)
            if not next_process(handle, C.byref(entry)):
                return rows
    finally:
        close(handle)


FILE_OPS = {1: "Created", 2: "Deleted", 3: "Changed", 4: "Renamed from", 5: "Renamed to"}


def decode_changes(data):
    offset = 0
    while offset + 12 <= len(data):
        advance, action, length = struct.unpack_from("<III", data, offset)
        start = offset + 12
        if length % 2 or start + length > len(data):
            break
        name = data[start:start + length].decode("utf-16-le", errors="replace")
        yield FILE_OPS.get(action, f"Action {action}"), name
        if advance < 12 or advance > len(data) - offset:
            break
        offset += advance


def watch_folder(folder, stop, ready, emit):
    """Events describe folder changes, not which process caused them."""
    handle = open_directory(str(folder), 1, 7, None, 3, 0x42000000, None)
    if handle == INVALID_HANDLE:
        emit("Notice", "", "Folder unavailable", str(folder), str(C.WinError(C.get_last_error())))
        ready.set()
        return
    event = make_event(None, True, False, None)
    if not event:
        close(handle)
        ready.set()
        emit("Notice", "", "Watcher failed", str(folder), str(C.WinError(C.get_last_error())))
        return
    buf = C.create_string_buffer(65536)
    count = W.DWORD()
    ov = Overlapped(event=event)
    pending = False
    try:
        while not stop.is_set():
            reset_event(event)
            ok = read_changes(handle, buf, len(buf), True, 0x5B, None, C.byref(ov), None)
            error = C.get_last_error()
            if not ok and error != 997:  # ERROR_IO_PENDING
                if error == 1022:
                    emit("Notice", "", "Folder events lost", str(folder), "Watcher buffer overflowed")
                    continue
                raise C.WinError(error)
            pending = True
            ready.set()
            while not stop.is_set():
                state = wait(event, 100)
                if state == 0:
                    break
                if state != 258:
                    raise C.WinError(C.get_last_error())
            if stop.is_set():
                return
            ok = result(handle, C.byref(ov), C.byref(count), False)
            pending = False
            if not ok or not count.value:
                emit("Notice", "", "Folder events lost", str(folder), "Watcher could not read a batch")
                if not ok and C.get_last_error() != 1022:
                    return
                continue
            for operation, name in decode_changes(buf.raw[:count.value]):
                emit("Folder", "—", operation, str(Path(folder) / name), "Process not attributed")
    except OSError as exc:
        emit("Notice", "", "Watcher error", str(folder), str(exc))
    finally:
        ready.set()
        if pending:
            cancel(handle, C.byref(ov))
            result(handle, C.byref(ov), C.byref(count), True)
        close(event)
        close(handle)


def image_path(pid, fallback):
    handle = open_process(0x1000, False, pid)
    if not handle:
        return fallback
    try:
        path = C.create_unicode_buffer(32768)
        length = W.DWORD(len(path))
        return path.value if query_image(handle, 0, path, C.byref(length)) else fallback
    finally:
        close(handle)


def command_for(path):
    if path.suffix.casefold() == ".msi":
        folder = C.create_unicode_buffer(32768)
        size = system_directory(folder, len(folder))
        if not size or size >= len(folder):
            raise C.WinError(C.get_last_error())
        return [str(Path(folder.value) / "msiexec.exe"), "/i", str(path)]
    if path.suffix.casefold() == ".exe":
        return [str(path)]
    raise ValueError("Select a Windows .exe or .msi file.")


def trace(command, directory, folder, stop, emit, *, creationflags=0):
    """Observe the launched process and children while they remain visible in snapshots."""
    watching = threading.Event()
    watcher = threading.Thread(target=watch_folder, args=(folder, stop, watching, emit), daemon=True)
    watcher.start()
    try:
        watching.wait(1.5)
        if stop.is_set():
            return
        before = set(process_table())
        launch_time = time.monotonic()
        process = subprocess.Popen(command, cwd=directory, shell=False, creationflags=creationflags)
        name = Path(command[0]).name
        active = {process.pid: name}
        emit("Process", str(process.pid), "Started", command[-1] if len(command) == 3 and command[1] == "/i" else str(command[0]),
             f"Image: {command[0]} | Launched with current user permissions", launch_time)
        quiet_since = None
        while not stop.is_set():
            table = process_table()
            # Resolve grandchildren even when the snapshot enumerates them before their parents.
            unseen = {pid: row for pid, row in table.items() if pid not in before and pid not in active}
            while True:
                children = [(pid, parent, exe) for pid, (parent, exe) in unseen.items() if parent in active]
                if not children:
                    break
                for pid, parent, exe in children:
                    active[pid] = exe
                    unseen.pop(pid)
                    emit("Process", str(pid), "Child observed", image_path(pid, exe), f"{exe} | Parent PID {parent}")
            for pid, exe in list(active.items()):
                exit_code = process.poll() if pid == process.pid else None
                if (pid == process.pid and exit_code is not None) or (pid != process.pid and pid not in table):
                    del active[pid]
                    details = f"Exit code {exit_code}" if pid == process.pid else "No longer in snapshot"
                    emit("Process", str(pid), "Exited", exe, details)
            if not active:
                quiet_since = quiet_since or time.monotonic()
                if time.monotonic() - quiet_since >= 1.5:
                    break
            stop.wait(0.10)
    except (OSError, ValueError) as exc:
        emit("Notice", "", "Could not trace", str(command[0]), str(exc))
    finally:
        stop.set()
        watcher.join(timeout=2)
