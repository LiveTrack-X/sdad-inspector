#!/usr/bin/env python3
"""Explicit local verification recorder. No declaration discovery or state writes."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import signal
import subprocess
import sys
import threading
from datetime import datetime, timezone
from uuid import uuid4

SCHEMA = "sdad.verification-receipt"
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_REVIEW_SOURCE_BYTES = 16 * 1024 * 1024
MAX_LOG_BYTES = 64 * 1024
MAX_FILES = 32
MAX_RECEIPT_BYTES = 64 * 1024
MAX_STATE_BYTES = 64 * 1024
MAX_STATE_LINES = 500
SENSITIVE = {".git", ".env", ".npmrc", ".pypirc", "credentials", "credentials.json", "cookies", "cookies.json", "id_rsa", "id_ed25519"}
DEVICES = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _checked_parts(relative: str) -> tuple[str, ...]:
    path = PurePosixPath(relative)
    if not relative or len(relative) > 1024 or "\\" in relative or ":" in relative or "\x00" in relative or path.is_absolute() or any(p in {"", ".", ".."} for p in relative.split("/")):
        raise ValueError("Paths must be normalized project-relative paths.")
    for part in path.parts:
        if part.endswith((".", " ")) or part.split(".")[0].casefold() in DEVICES or any(ord(char) < 32 or char in '<>"|?*' for char in part):
            raise ValueError("Ambiguous or device path is not supported.")
        if part.casefold() in SENSITIVE or part.casefold().startswith(".env") or Path(part).suffix.casefold() in {".key", ".pem", ".p12", ".pfx"}:
            raise ValueError("Sensitive path class is not supported.")
    return path.parts


def project_path(root: Path, relative: str, *, directory: bool = False) -> Path:
    if directory and relative == ".":
        return root
    cursor = root
    for part in _checked_parts(relative):
        cursor = cursor / part
        if cursor.is_symlink() or (hasattr(cursor, "is_junction") and cursor.is_junction()):
            raise ValueError("Linked paths are not supported.")
    if not cursor.resolve().is_relative_to(root):
        raise ValueError("Path escapes project.")
    if cursor.exists() and (cursor.is_dir() != directory or (not directory and (not cursor.is_file() or cursor.stat().st_nlink != 1))):
        raise ValueError("Expected an unlinked regular file or directory.")
    return cursor


def identity(root: Path, relative: str) -> tuple[dict | None, str | None]:
    try:
        path = project_path(root, relative)
        with path.open("rb") as stream:
            before = os.fstat(stream.fileno())
            data = stream.read(MAX_FILE_BYTES + 1)
            after = os.fstat(stream.fileno())
        if len(data) > MAX_FILE_BYTES:
            return None, "source_size_limit"
        current = project_path(root, relative).stat()
        if any((before.st_size, before.st_mtime_ns, before.st_ino) != (item.st_size, item.st_mtime_ns, item.st_ino) for item in (after, current)) or len(data) != after.st_size:
            return None, "source_changed_while_reading"
        return {"sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}, None
    except (OSError, ValueError, RuntimeError):
        return None, "source_unreadable_or_unsafe"


def _connection_path(root: Path, relative: str, *, directory: bool = False) -> Path:
    if not isinstance(relative, str) or any(part.casefold().startswith(".env") for part in relative.split("/")):
        raise ValueError("Unsafe connection metadata path.")
    return project_path(root, relative, directory=directory)


def _bounded_read(root: Path, relative: str, maximum: int) -> bytes:
    path = _connection_path(root, relative)
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        if before.st_size > maximum:
            raise ValueError("Input exceeds its read budget.")
        data = stream.read(maximum)
        after = os.fstat(stream.fileno())
    current = _connection_path(root, relative).stat()
    if any((before.st_size, before.st_mtime_ns, before.st_ino) != (item.st_size, item.st_mtime_ns, item.st_ino) for item in (after, current)) or len(data) != after.st_size:
        raise ValueError("Input changed while reading.")
    return data


def _unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate receipt field.")
        result[key] = value
    return result


def _validate_connection_receipt(root: Path, relative: str, value: object, *, review: bool = False) -> dict:
    """Validate the optional v1 envelope, without evaluating execution claims.

    Kept local so the checkout CLI never imports an installed Inspector engine.
    Inspector independently validates the same envelope when it reads a receipt.
    """
    def keys(item, names):
        return isinstance(item, dict) and set(item) == set(names.split())
    def text(item):
        return isinstance(item, str) and bool(item.strip()) and len(item) <= 1024 and "\x00" not in item
    def digest(item):
        return isinstance(item, str) and re.fullmatch(r"[0-9a-f]{64}", item) is not None
    def source_identity(item):
        return item is None or (keys(item, "sha256 size") and digest(item["sha256"]) and type(item["size"]) is int and 0 <= item["size"] <= MAX_FILE_BYTES)
    def path(item, *, directory=False):
        if not text(item):
            raise ValueError("Unsafe receipt metadata path.")
        if review:
            # Keep a valid historical record readable when a source disappears
            # or becomes unsafe. Check the filesystem only at the bounded read.
            _checked_parts(item)
        else:
            _connection_path(root, item, directory=directory)
    if not keys(value, "schema version id packet requirement scope cwd command started_at ended_at outcome exit_code source_stability sources log limits") or value["schema"] != SCHEMA or type(value["version"]) is not int or value["version"] != 1:
        raise ValueError("Unsupported or incomplete verification receipt.")
    if any(not text(value[key]) for key in ("id", "packet", "requirement", "scope")):
        raise ValueError("Invalid receipt scope.")
    if value["cwd"] != ".":
        if not text(value["cwd"]):
            raise ValueError("Invalid command directory.")
        path(value["cwd"], directory=True)
    command = value["command"]
    if not keys(command, "argv platform python_version") or not text(command["platform"]) or not text(command["python_version"]) or not isinstance(command["argv"], list) or not 1 <= len(command["argv"]) <= 128 or any(not isinstance(arg, str) or "\x00" in arg for arg in command["argv"]) or not command["argv"][0] or sum(len(arg) for arg in command["argv"]) > 8192:
        raise ValueError("Invalid command metadata.")
    for key in ("started_at", "ended_at"):
        if not isinstance(value[key], str) or not value[key].endswith("Z") or datetime.fromisoformat(value[key].replace("Z", "+00:00")).tzinfo is None:
            raise ValueError("Invalid receipt timestamp.")
    outcome, code = value["outcome"], value["exit_code"]
    if not isinstance(outcome, str) or outcome not in {"passed", "failed", "timeout", "start_failed", "interrupted"} or not (code is None or type(code) is int):
        raise ValueError("Invalid receipt outcome.")
    if (outcome == "passed" and code != 0) or (outcome == "failed" and (code is None or code == 0)) or (outcome not in {"passed", "failed"} and code is not None):
        raise ValueError("Receipt outcome and exit code disagree.")
    sources = value["sources"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= MAX_FILES:
        raise ValueError("Invalid receipt sources.")
    source_paths = []
    for source in sources:
        if not keys(source, "path before after error") or not source_identity(source["before"]) or not source_identity(source["after"]) or not (source["error"] is None or text(source["error"])):
            raise ValueError("Invalid receipt source identity.")
        if (source["before"] is None or source["after"] is None) and source["error"] is None:
            raise ValueError("Missing source identity requires an explicit limit.")
        path(source["path"])
        source_paths.append(source["path"].casefold())
    if len(set(source_paths)) != len(source_paths):
        raise ValueError("Duplicate receipt source.")
    stability = "changed" if any(s["before"] is not None and s["after"] is not None and s["before"] != s["after"] for s in sources) else "unknown" if any(s["error"] for s in sources) else "stable"
    if value["source_stability"] != stability:
        raise ValueError("Receipt source stability contradicts its identities.")
    log = value["log"]
    if not keys(log, "path sha256 bytes total_bytes truncated complete") or not digest(log["sha256"]) or type(log["bytes"]) is not int or not 0 <= log["bytes"] <= MAX_LOG_BYTES or type(log["total_bytes"]) is not int or log["total_bytes"] < log["bytes"] or type(log["truncated"]) is not bool or type(log["complete"]) is not bool or log["truncated"] != (log["total_bytes"] > log["bytes"]):
        raise ValueError("Invalid receipt log metadata.")
    path(log["path"])
    if log["path"].casefold() == relative.casefold() or log["path"].casefold() in source_paths or relative.casefold() in source_paths:
        raise ValueError("Receipt, log and sources must be distinct.")
    if not isinstance(value["limits"], list) or len(value["limits"]) > 12 or any(not text(item) for item in value["limits"]):
        raise ValueError("Invalid receipt limits.")
    return value


def _inspect_connection_state(state_text: str):
    # The bundled State v2 parser is authoritative; do not parse YAML a second way.
    script_dir = str(Path(__file__).resolve().parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    old_bytecode_setting = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        from sdad_validator.state_contract import inspect_state
    finally:
        sys.dont_write_bytecode = old_bytecode_setting

    if len(state_text.splitlines()) > MAX_STATE_LINES:
        raise ValueError("State exceeds Inspector's 500-line connection budget.")
    state = inspect_state(state_text)
    if state.state_version != 2 or state.snapshot is None or any(issue.severity == "error" for issue in state.issues):
        raise ValueError("A valid current State v2 file is required.")
    return state.snapshot


def _read_receipt(root: Path, receipt: str, *, review: bool = False) -> tuple[bytes, dict]:
    if not root.is_dir() or not receipt.casefold().endswith(".json"):
        raise ValueError("Expected a project directory and an explicit .json receipt.")
    raw = _bounded_read(root, receipt, MAX_RECEIPT_BYTES)
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
    return raw, _validate_connection_receipt(root, receipt, value, review=review)


def preview_connection(*, project: Path, receipt: str) -> dict:
    """Propose a minimal state line edit; never write, discover or run commands."""
    root = project.resolve(strict=True)
    raw_receipt, value = _read_receipt(root, receipt)
    raw_state = _bounded_read(root, "sdad-state.yaml", MAX_STATE_BYTES)
    state_text = raw_state.decode("utf-8")
    state = _inspect_connection_state(state_text)
    routes = state.routed_docs
    # Existing aliases should not become duplicate registrations on Windows.
    registered = any(route.value == receipt or (os.name == "nt" and route.value.casefold() == receipt.casefold()) for route in routes)
    suggestion = None
    if not registered:
        lines = state_text.splitlines(keepends=True)
        newline = "\r\n" if "\r\n" in state_text else "\n"
        quoted = json.dumps(receipt, ensure_ascii=False)
        if routes:
            index = routes[-1].line - 1
            old = lines[index]
            indent = re.match(r"^ *", old).group()
            replacement = [old if old.endswith("\n") else old + newline, indent + "- " + quoted + newline]
        else:
            index = next(i for i, line in enumerate(lines) if re.match(r"^\ufeff?routed_docs:", line))
            old = lines[index]
            if not re.match(r"^\ufeff?routed_docs:\s*\[\]", old):
                raise ValueError("Empty routed_docs must use the supported [] form.")
            header = re.sub(r"^(\ufeff?routed_docs:)\s*\[\]", r"\1", old, count=1)
            replacement = [header if header.endswith("\n") else header + newline, "  - " + quoted + newline]
        proposed = "".join([*lines[:index], *replacement, *lines[index + 1:]])
        if len(proposed.encode("utf-8")) > MAX_STATE_BYTES or len(proposed.splitlines()) > MAX_STATE_LINES:
            raise ValueError("Proposed registration would exceed Inspector's state read budget; no registration proposed.")
        checked = _inspect_connection_state(proposed)
        if [route.value for route in checked.routed_docs] != [*(route.value for route in routes), receipt]:
            raise ValueError("Unable to preserve the state registration contract.")
        suggestion = {"start_line": index + 1, "delete_count": 1, "expected_lines": [old], "replacement_lines": replacement,
                      "instruction": f"After confirming state_sha256 still matches, replace line {index + 1} with replacement_lines; preserve every other line."}
    return {"mode": "connection_preview", "receipt": receipt,
            "receipt_sha256": hashlib.sha256(raw_receipt).hexdigest(), "state_path": "sdad-state.yaml",
            "state_sha256": hashlib.sha256(raw_state).hexdigest(),
            "registration": "already_registered" if registered else "missing",
            "current_packet": state.active_packet["id"].value, "receipt_packet": value["packet"],
            "suggestion": suggestion,
            "limits": ["Preview only: project files and execution state were not changed.",
                       "Recreate this preview after any state edit; line edits are bound to state_sha256.",
                       "Registration is selection, not source/log verification or acceptance. Historical packets stay historical."]}


def _review_sources(root: Path, sources: list[dict], spec_path: str | None) -> tuple[list[dict], bytes | None]:
    """Match Inspector's bounded, per-file observations, including mixed results."""
    budget = MAX_REVIEW_SOURCE_BYTES
    results = []
    spec = None
    for source in sources:
        path = source["path"]
        # A failed read may already have consumed the entire allowance.
        allowance = min(MAX_FILE_BYTES, budget)
        budget -= allowance
        data = None
        if allowance:
            try:
                data = _bounded_read(root, path, allowance)
                budget += allowance - len(data)
            except (OSError, ValueError, RuntimeError):
                pass
        if data is None:
            match, reason = "unknown", "source_unreadable_unsafe_or_over_budget"
        elif source["error"] or source["before"] is None or source["after"] is None:
            match, reason = "unknown", "receipt_source_incomplete"
        elif source["before"] != source["after"]:
            match, reason = "changed", "changed_during_run"
        elif source["after"] == {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}:
            match, reason = "matched", "declared_bytes_match"
            if path == spec_path:
                spec = data
        else:
            match, reason = "changed", "changed_since_run"
        results.append({"path": path, "match": match, "reason": reason})
    return results, spec


def review_receipt(*, project: Path, receipt: str) -> dict:
    """Review one routed observation without executing its command or rating completion."""
    return _review(project, receipt, compare=False)


def review_evaluation(*, project: Path, receipt: str) -> dict:
    """Compare one selected observation with its pinned SPEC, without re-running it."""
    return _review(project, receipt, compare=True)


def _review(project: Path, receipt: str, *, compare: bool) -> dict:
    root = project.resolve(strict=True)
    raw_state = _bounded_read(root, "sdad-state.yaml", MAX_STATE_BYTES)
    state = _inspect_connection_state(raw_state.decode("utf-8"))
    if receipt not in {route.value for route in state.routed_docs}:
        raise ValueError("Select the exact receipt path registered in routed_docs.")
    raw_receipt, value = _read_receipt(root, receipt, review=True)
    packet = state.active_packet["id"].value
    validation_for = state.scalar("validation_for")
    active_spec = state.scalar("active_spec")
    spec_path = active_spec.value if compare and active_spec else None
    sources, spec = _review_sources(root, value["sources"], spec_path)
    matches = {source["match"] for source in sources}
    source_match = "changed" if "changed" in matches else "unknown" if "unknown" in matches else "matched"
    # A difference between the start and end of a run does not establish
    # another change after it. Preserve the original comparison for Inspector.
    files_since_run = "matched" if matches == {"matched"} else "unknown"
    if any(source["reason"] == "changed_since_run" for source in sources):
        files_since_run = "changed"
    log = value["log"]
    try:
        retained = _bounded_read(root, log["path"], MAX_LOG_BYTES)
        same = len(retained) == log["bytes"] and hashlib.sha256(retained).hexdigest() == log["sha256"]
        log_match = "matched" if same else "changed"
    except (OSError, ValueError, RuntimeError):
        retained = None
        log_match = "unknown"

    # Do not associate observations with a different registration or run.
    if (_bounded_read(root, receipt, MAX_RECEIPT_BYTES) != raw_receipt
            or _bounded_read(root, "sdad-state.yaml", MAX_STATE_BYTES) != raw_state):
        raise ValueError("Receipt or state changed during review. Read it again.")
    if compare:
        # The connection-state reader already placed the trusted scripts path
        # on sys.path. Keep isolated, read-only invocations free of bytecode.
        previous = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            from sdad_validator.evaluation import evaluate
        finally:
            sys.dont_write_bytecode = previous
        evaluation = evaluate(receipt=value, packet=packet, validation_relation=state.validation_packet_relation(),
                              active_spec=spec_path, spec=spec, source_match=source_match,
                              log_match=log_match, retained=retained)
        return {"mode": "evaluation", "version": 1, "id": value["id"], "packet": value["packet"],
                "requirement": value["requirement"], "outcome": value["outcome"], "evaluation": evaluation}
    return {
        "mode": "receipt_review", "version": 1, "read_at": stamp(),
        "receipt": receipt, "receipt_sha256": hashlib.sha256(raw_receipt).hexdigest(),
        "state_sha256": hashlib.sha256(raw_state).hexdigest(),
        "current_packet": packet, "receipt_packet": value["packet"],
        "packet_relation": "current" if value["packet"] == packet else "historical",
        "validation_for": validation_for.value if validation_for else None,
        "validation_relation": state.validation_packet_relation(),
        "id": value["id"], "requirement": value["requirement"], "scope": value["scope"],
        "ended_at": value["ended_at"], "outcome": value["outcome"], "exit_code": value["exit_code"],
        "source_stability": value["source_stability"], "source_match": source_match,
        "files_since_run": files_since_run, "sources": sources,
        "log_match": log_match, "log": {k: log[k] for k in ("bytes", "total_bytes", "truncated", "complete")},
        "recorded_limits": value["limits"],
        "limits": ["Unsigned record. The outcome describes the recorded command only.",
                   "Compare the stated scope with the current requirement. External state, coverage and owner acceptance are unverified."],
    }


class WindowsJob:
    """Assign a suspended child before it can spawn descendants, then resume it."""
    def __init__(self, process: subprocess.Popen):
        from ctypes import wintypes as w
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        class Basic(ctypes.Structure):
            _fields_ = [("ProcessTime", ctypes.c_int64), ("JobTime", ctypes.c_int64), ("Flags", w.DWORD), ("Min", ctypes.c_size_t), ("Max", ctypes.c_size_t), ("Processes", w.DWORD), ("Affinity", ctypes.c_size_t), ("Priority", w.DWORD), ("Scheduling", w.DWORD)]
        class IO(ctypes.Structure):
            _fields_ = [(name, ctypes.c_uint64) for name in ("ReadOps", "WriteOps", "OtherOps", "ReadBytes", "WriteBytes", "OtherBytes")]
        class Extended(ctypes.Structure):
            _fields_ = [("Basic", Basic), ("IO", IO), ("ProcessMemory", ctypes.c_size_t), ("JobMemory", ctypes.c_size_t), ("PeakProcess", ctypes.c_size_t), ("PeakJob", ctypes.c_size_t)]
        class ThreadEntry(ctypes.Structure):
            _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD), ("base", w.LONG), ("delta", w.LONG), ("flags", w.DWORD)]
        k.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]; k.CreateJobObjectW.restype = w.HANDLE
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
        k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]; k.CreateToolhelp32Snapshot.restype = w.HANDLE
        k.Thread32First.argtypes = [w.HANDLE, ctypes.POINTER(ThreadEntry)]
        k.Thread32Next.argtypes = [w.HANDLE, ctypes.POINTER(ThreadEntry)]
        k.OpenThread.argtypes = [w.DWORD, w.BOOL, w.DWORD]; k.OpenThread.restype = w.HANDLE
        k.ResumeThread.argtypes = [w.HANDLE]; k.ResumeThread.restype = w.DWORD
        k.CloseHandle.argtypes = [w.HANDLE]
        self.kernel = k
        self.handle = k.CreateJobObjectW(None, None)
        try:
            limits = Extended(); limits.Basic.Flags = 0x2000  # KILL_ON_JOB_CLOSE, no breakaway
            if not self.handle or not k.SetInformationJobObject(self.handle, 9, ctypes.byref(limits), ctypes.sizeof(limits)) or not k.AssignProcessToJobObject(self.handle, w.HANDLE(int(process._handle))):
                raise OSError("Cannot contain command descendants.")
            snapshot = k.CreateToolhelp32Snapshot(4, 0)
            if snapshot == ctypes.c_void_p(-1).value:
                raise OSError("Cannot find suspended command thread.")
            resumed = False
            try:
                entry = ThreadEntry(); entry.size = ctypes.sizeof(entry)
                present = k.Thread32First(snapshot, ctypes.byref(entry))
                while present:
                    if entry.pid == process.pid:
                        thread = k.OpenThread(2, False, entry.tid)
                        if thread:
                            try:
                                resumed = k.ResumeThread(thread) != 0xFFFFFFFF
                            finally:
                                k.CloseHandle(thread)
                        break
                    present = k.Thread32Next(snapshot, ctypes.byref(entry))
            finally:
                k.CloseHandle(snapshot)
            if not resumed:
                raise OSError("Cannot resume contained command.")
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None


def collect(*, project: Path, output: str, files: list[str], argv: list[str], packet: str,
            requirement: str, scope: str, cwd: str = ".", timeout: float = 300,
            log_bytes: int = 0) -> dict:
    root = project.resolve(strict=True)
    if not root.is_dir() or not 0 < timeout <= 3600 or not 0 <= log_bytes <= MAX_LOG_BYTES:
        raise ValueError("Invalid project or execution budget.")
    if not argv or not argv[0] or len(argv) > 128 or sum(len(arg) for arg in argv) > 8192 or any("\x00" in arg for arg in argv):
        raise ValueError("Command argv is missing or exceeds the budget.")
    if any(not isinstance(value, str) or not value.strip() or len(value) > 1024 for value in (packet, requirement, scope)):
        raise ValueError("Packet, requirement and scope are required bounded text.")
    if not 1 <= len(files) <= MAX_FILES or len({name.casefold() for name in files}) != len(files):
        raise ValueError("Specify 1 to 32 distinct relevant files.")
    if len(json.dumps([files, argv, packet, requirement, scope, cwd, output], ensure_ascii=False).encode("utf-8")) > 24 * 1024:
        raise ValueError("Receipt input metadata exceeds the 24 KiB budget.")
    destination = project_path(root, output)
    if destination.suffix != ".json" or not destination.parent.is_dir():
        raise ValueError("Receipt requires a .json path in an existing directory.")
    log_relative = output + ".log"
    log_path = project_path(root, log_relative)
    working = project_path(root, cwd, directory=True)
    if not working.is_dir():
        raise ValueError("Command cwd does not exist.")
    source_paths = [project_path(root, name) for name in files]
    if any(path in {destination, log_path} for path in source_paths):
        raise ValueError("Receipt/log must not overlap a declared source.")
    if destination.exists() or log_path.exists():
        raise ValueError("Receipt/log already exists; choose a fresh output path.")
    sources = []
    for name in files:
        value, error = identity(root, name)
        sources.append({"path": name, "before": value, "after": None, "error": error})
    # Exclusive reservation happens before execution. Even a failed capture is never overwritten.
    with destination.open("x", encoding="utf-8") as receipt_stream, log_path.open("xb") as log_stream:
        receipt = {"schema": SCHEMA, "version": 1, "id": str(uuid4()), "packet": packet,
                   "requirement": requirement, "scope": scope, "cwd": cwd,
                   "command": {"argv": argv, "platform": platform.system(), "python_version": platform.python_version()},
                   "started_at": stamp(), "ended_at": None, "outcome": "start_failed", "exit_code": None,
                   "source_stability": "unknown", "sources": sources, "log": None,
                   "limits": ["Local unsigned observation; not semantic verification or owner acceptance.",
                              "Hashes cover only declared files at observation boundaries; transient changes may be missed.",
                              "Descendants are terminated when the root process exits; checks must wait for their own child work.",
                              "Command arguments are retained verbatim; log text is opt-in and may contain sensitive data."]}
        receipt_stream.write(json.dumps({"schema": SCHEMA, "version": 1, "capture_incomplete": True}) + "\n")
        receipt_stream.flush()
        process = None; job = None; reader = None
        counts = {"total": 0, "stored": 0, "error": False}
        digest = hashlib.sha256()
        stop_reading = threading.Event()
        def drain() -> None:
            try:
                while True:
                    if os.name != "nt":
                        import select
                        if stop_reading.is_set():
                            break
                        if not select.select([process.stdout], [], [], 0.1)[0]:
                            continue
                    chunk = os.read(process.stdout.fileno(), 8192)
                    if not chunk:
                        break
                    counts["total"] += len(chunk)
                    retained = chunk[:max(0, log_bytes - counts["stored"])]
                    log_stream.write(retained); digest.update(retained)
                    counts["stored"] += len(retained)
            except (OSError, ValueError):
                counts["error"] = True
        try:
            options = {"creationflags": 0x00000004 | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
            process = subprocess.Popen(argv, cwd=working, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, shell=False, **options)
            if os.name == "nt":
                job = WindowsJob(process)
            reader = threading.Thread(target=drain, daemon=True); reader.start()
            process.wait(timeout=timeout)
            receipt["exit_code"] = process.returncode
            receipt["outcome"] = "passed" if process.returncode == 0 else "failed"
        except subprocess.TimeoutExpired:
            receipt["outcome"] = "timeout"
        except KeyboardInterrupt:
            receipt["outcome"] = "interrupted"
        except (OSError, ValueError):
            receipt["outcome"] = "start_failed"
        finally:
            if job is not None:
                job.close()
            if process is not None:
                if os.name != "nt":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                elif process.poll() is None:
                    process.kill()
                process.wait()
                if reader:
                    reader.join(timeout=2)
                    if reader.is_alive():
                        counts["error"] = True
                        receipt["limits"].append("Output drain incomplete; detached descendants are outside POSIX process-group containment.")
                        stop_reading.set()
                        reader.join(timeout=1)
                if not reader or not reader.is_alive():
                    process.stdout.close()
        receipt["ended_at"] = stamp()
        for source in sources:
            source["after"], error = identity(root, source["path"])
            source["error"] = source["error"] or error
        receipt["source_stability"] = ("changed" if any(s["before"] is not None and s["after"] is not None and s["before"] != s["after"] for s in sources)
                                       else "unknown" if any(s["error"] for s in sources) else "stable")
        log_stream.flush()
        receipt["log"] = {"path": log_relative, "sha256": digest.hexdigest(), "bytes": counts["stored"],
                          "total_bytes": counts["total"], "truncated": counts["total"] > counts["stored"], "complete": not counts["error"]}
        receipt_stream.seek(0); receipt_stream.truncate()
        receipt_stream.write(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        receipt_stream.flush()
    return receipt


def _compact_review_json(result: dict) -> str:
    # Redirected Windows output may use a local code page. ASCII escapes keep
    # those pipes readable by UTF-8 JSON consumers without changing stdout.
    encoding = (getattr(sys.stdout, "encoding", None) or "").lower().replace("-", "")
    line = json.dumps(result, ensure_ascii=encoding != "utf8", separators=(",", ":"))
    # An unsigned JSON string can contain an escaped, unpaired surrogate.
    # Preserve it as a JSON escape even when the terminal accepts UTF-8.
    return line.encode("utf-8", errors="backslashreplace").decode("utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, epilog="argv is recorded verbatim. Avoid secrets. Logs default to no retained text. The command may write files; this recorder is not a sandbox.")
    parser.add_argument("--project", type=Path, required=True)
    read_mode = parser.add_mutually_exclusive_group()
    read_mode.add_argument("--preview-connection", metavar="RECEIPT", help="Read-only preview of explicitly registering one receipt in State v2 routed_docs")
    read_mode.add_argument("--review-receipt", metavar="RECEIPT", help="Compare one routed State v2 receipt with the active packet, declared files and retained log, without running it")
    read_mode.add_argument("--review-evaluation", metavar="RECEIPT", help="Compare a registered eval:ID run with its SPEC thresholds. Exit 0 met, 1 missed or guard failed, 2 unverified or invalid")
    parser.add_argument("--output", help="Fresh project-relative .json receipt; creates only it and a sibling .json.log")
    parser.add_argument("--file", action="append", dest="files")
    for name in ("packet", "requirement", "scope"):
        parser.add_argument("--" + name)
    parser.add_argument("--cwd")
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--log-bytes", type=int)
    parser.add_argument("argv", nargs=argparse.REMAINDER)
    args = vars(parser.parse_args(argv))
    preview = args.pop("preview_connection")
    review = args.pop("review_receipt")
    evaluation = args.pop("review_evaluation")
    selected = [(option, path) for option, path in (
        ("--preview-connection", preview), ("--review-receipt", review), ("--review-evaluation", evaluation)
    ) if path is not None]
    if selected:
        option, path = selected[0]
        if any(value is not None for key, value in args.items() if key not in {"project", "argv"}) or args["argv"]:
            parser.error(f"{option} accepts only --project and an explicit receipt path.")
        try:
            if preview is not None:
                result = preview_connection(project=args["project"], receipt=path)
            elif evaluation is not None:
                result = review_evaluation(project=args["project"], receipt=path)
            else:
                result = review_receipt(project=args["project"], receipt=path)
        except (OSError, ValueError, RuntimeError, RecursionError) as exc:
            message = "Connection not proposed" if preview is not None else "Receipt review unavailable"
            print(f"{message}: {exc}", file=sys.stderr)
            return 2
        print(json.dumps(result, ensure_ascii=False) if preview is not None else _compact_review_json(result))
        if evaluation is not None:
            codes = {"target_met": 0, "target_missed": 1, "guard_failed": 1, "unverified": 2}
            return codes[result["evaluation"]["status"]]
        return 0
    missing = [name for name in ("output", "files", "packet", "requirement", "scope") if args[name] is None]
    if missing:
        parser.error("collection requires " + ", ".join("--file" if name == "files" else "--" + name for name in missing))
    for name, default in (("cwd", "."), ("timeout", 300), ("log_bytes", 0)):
        if args[name] is None:
            args[name] = default
    if args["argv"][:1] == ["--"]:
        args["argv"] = args["argv"][1:]
    try:
        result = collect(**args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Receipt not collected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"receipt": args["output"], "outcome": result["outcome"], "source_stability": result["source_stability"]}))
    return 0 if result["outcome"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
