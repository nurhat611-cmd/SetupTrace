"""Portable parsing and export functions for SetupTrace."""
import csv
from dataclasses import dataclass
import re
from pathlib import Path, PureWindowsPath

LIMIT = 12000


@dataclass(frozen=True)
class Event:
    seconds: float
    source: str
    pid: str
    operation: str
    path: str
    detail: str
    timestamp: str = ""
    result: str = ""
    live: bool = False


def clock_seconds(text):
    match = re.fullmatch(r"(\d\d?):(\d\d):(\d\d)(?:[.,](\d+))?\s*(AM|PM)?", text.strip(), re.I)
    if not match:
        raise ValueError("Expected an English Procmon ‘Time of Day’ column.")
    h, m, s = map(int, match.group(1, 2, 3))
    fraction = float("0." + (match.group(4) or "0"))
    mode = match.group(5)
    if m >= 60 or s >= 60 or (not mode and h >= 24) or (mode and not 1 <= h <= 12):
        raise ValueError(f"Invalid time: {text}")
    if mode:
        h = h % 12 + (12 if mode.upper() == "PM" else 0)
    return h * 3600 + m * 60 + s + fraction


def import_procmon(path):
    with Path(path).open("rb") as raw:
        bom = raw.read(2)
    encoding = "utf-16" if bom in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    with Path(path).open(encoding=encoding, errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        fields = {x.strip().casefold(): x for x in (reader.fieldnames or []) if x}
        if not {"time of day", "process name", "pid", "operation", "path"}.issubset(fields):
            raise ValueError("Expected Procmon CSV with Time of Day, Process Name, PID, Operation and Path.")
        rows, zero, previous, day = [], None, None, 0
        for row in reader:
            def read(key):
                return row.get(fields.get(key), "") or ""

            sec = clock_seconds(read("time of day"))
            if previous is not None and previous - sec > 43200:
                day += 86400
            previous = sec
            sec += day
            zero = sec if zero is None else zero
            detail = " | ".join(x for x in (read("result"), read("detail")) if x)
            rows.append(Event(sec - zero, read("process name"), read("pid"), read("operation"),
                              read("path"), detail, format_clock(sec), read("result")))
            if len(rows) > LIMIT:
                return rows[:LIMIT], True
    return rows, False


def export_csv(path, rows):
    def safe(s):
        return "'" + s if s.lstrip().startswith(("=", "+", "-", "@")) or s.startswith(("\t", "\r", "\n")) else s

    with Path(path).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("Time", "ElapsedSeconds", "Source", "PID", "Operation", "Path", "Result", "Detail"))
        for row in rows:
            writer.writerow((row.timestamp, f"{row.seconds:.3f}", *(safe(s) for s in (row.source, row.pid, row.operation, row.path, row.result, row.detail))))


MUTATIONS = {"created", "deleted", "changed", "renamed from", "renamed to",
             "writefile", "setbasicinformationfile", "setendoffileinformationfile",
             "setallocationinformationfile", "setrenameinformationfile",
             "setdispositioninformationfile", "setdispositioninformationex",
             "setrenameinformationex", "regsetvalue", "regdeletevalue", "regdeletekey",
             "regcreatekey", "regsetkeysecurity"}


def format_clock(seconds):
    seconds = int(seconds) % 86400
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


def is_change(row):
    """True for recorded change events or successful mutation requests."""
    op = row.operation.casefold()
    if row.result and row.result.casefold() != "success":
        return False
    if op == "regcreatekey":
        return "reg_created_new_key" in row.detail.casefold()
    if op == "createfile":
        return bool(row.result and re.search(r"openresult:\s*(created|overwritten|superseded)\b", row.detail, re.I))
    return op in MUTATIONS


def changed_locations(rows):
    locations = {}
    for row in rows:
        if not row.path or not is_change(row):
            continue
        kind = "Registry" if row.operation.casefold().startswith("reg") else "Folder"
        path = PureWindowsPath(row.path)
        if row.operation.casefold() not in ("regcreatekey", "regdeletekey", "regsetkeysecurity"):
            path = path.parent
        locations.setdefault((kind, str(path)), []).append(row)
    return locations
