#!/usr/bin/env python3
"""Read-only context inventory, route selection and bounded text pages.

This optional helper does not execute validation commands, archive files, infer
completion, or turn a context-size advisory into a Doctor failure.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Sequence, TextIO

# Keep a project-local copy of this reader free of import caches.
if __name__ == "__main__":
    sys.dont_write_bytecode = True
    # Python -I omits the entry point's directory. Resolve the checkout's
    # own validator the same way as Doctor, regardless of the project cwd.
    script_dir = str(Path(__file__).resolve().parent)
    if not sys.path or sys.path[0] != script_dir:
        sys.path.insert(0, script_dir)

from sdad_validator.checks.review_state import _visible_markdown_lines, markdown_headings as headings
from sdad_validator.diagnostics import DiagnosticError
from sdad_validator.project_view import FilesystemProjectView
from sdad_validator.state_contract import inspect_state

MAX_FILE_BYTES = 1_000_000
MAX_PAGE_BYTES = 50_000
MAX_PAGE_LINES = 500
MAX_ROUTE_BYTES = 4096
ROUTE_LABELS = {
    "explain": "Explain (“Why does saving fail?”)",
    "review": "Review/audit",
    "implement": "Implement/fix (“Could you fix saving?”)",
    "correct": "Correct; new/conflicting SPEC",
    "docs": "Docs cleanup",
    "resume": "Resume/handoff",
    "protected": "Protected action/owner decision",
    "claim": "Product/hardware/package/remote/public claim",
    "coordination": "Coordination/blocked/deferred/late result",
    "history": "Historical/reference intake",
}
ROUTE_HEADER = "| Intent | Read now | Update if changed | Normally omit |"
CONTROL_PATHS = (
    "sdad-state.yaml", "docs/INDEX.md", "docs/TODO-Open-Items.md",
    "review-findings.md", "docs/implementation-notes.md",
)


class ContextError(ValueError):
    pass


class _RevisionPin(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "provide only one expected revision")
        setattr(namespace, self.dest, values)


def load_text(view: FilesystemProjectView, path: str, limit: int = MAX_FILE_BYTES, *,
              preserve_bom: bool = False) -> tuple[str, str, int]:
    result = view.read_bytes(path, limit)
    if result.status != "ok":
        raise ContextError(f"Cannot read {path}: {result.status}")
    assert result.data is not None
    try:
        # inspect_state handles one leading BOM itself, just as it does in Doctor.
        text = result.data.decode("utf-8" if preserve_bom else "utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ContextError(f"Cannot read {path}: invalid UTF-8") from exc
    return text, hashlib.sha256(result.data).hexdigest(), len(result.data)


def read_page(view: FilesystemProjectView, path: str, *, start: int | None = None,
              count: int = 100, heading: str | None = None,
              expected_sha256: str | None = None) -> dict:
    if not 1 <= count <= MAX_PAGE_LINES:
        raise ContextError(f"lines must be between 1 and {MAX_PAGE_LINES}")
    text, digest, byte_count = load_text(view, path)
    if expected_sha256 is not None and expected_sha256 != digest:
        raise ContextError("Source changed; inspect the current revision before continuing")
    lines = text.splitlines()
    first, last = 1, len(lines)
    if heading is not None:
        entries = headings(lines)
        matches = [entry for entry in entries if entry[2] == heading]
        if len(matches) != 1:
            raise ContextError(f"Heading must match exactly once; found {len(matches)}")
        first, level, _ = matches[0]
        last = next((n - 1 for n, depth, _ in entries if n > first and depth <= level), last)
    position = first if start is None else start
    if position < first or position > last + 1:
        raise ContextError("start is outside the selected section")
    selected = []
    page_bytes = 0
    for line in lines[position - 1:min(last, position - 1 + count)]:
        size = len(line.encode("utf-8")) + 1
        if page_bytes + size > MAX_PAGE_BYTES:
            if not selected:
                raise ContextError("One line exceeds the page byte budget; use a more specific source or bounded search")
            break
        selected.append(line)
        page_bytes += size
    following = position + len(selected)
    payload = {
        "schema_version": 1, "path": path, "sha256": digest,
        "file_bytes": byte_count, "file_lines": len(lines),
        "heading": heading, "start": position, "end": following - 1,
        "page_bytes": page_bytes, "lines": selected,
        "truncated": following <= last,
        "next_start": following if following <= last else None,
        "continuation": "Use this sha256 with --expect-sha256 on the next page.",
    }
    # JSON escaping and metadata also consume the caller's context budget.
    while len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) > MAX_PAGE_BYTES:
        if not selected:
            raise ContextError("Page metadata exceeds the output budget")
        removed = selected.pop()
        page_bytes -= len(removed.encode("utf-8")) + 1
        following = position + len(selected)
        payload.update(end=following - 1, page_bytes=page_bytes,
                       truncated=following <= last, next_start=following if following <= last else None)
        if not selected:
            raise ContextError("One line exceeds the serialized output budget; use bounded search")
    return payload


def inventory(view: FilesystemProjectView) -> dict:
    paths = list(CONTROL_PATHS)
    # Paths and state metadata must describe the same revision even if a
    # concurrent writer replaces state while individual documents are read.
    state = load_text(view, "sdad-state.yaml", preserve_bom=True)
    parsed = inspect_state(state[0])
    if parsed.snapshot is not None:
        for key in ("active_spec", "current_handoff"):
            pointer = parsed.snapshot.scalar(key)
            if pointer and pointer.value and pointer.value not in paths:
                paths.append(pointer.value)
    records = []
    for path in paths:
        try:
            text, digest, size = state if path == "sdad-state.yaml" else load_text(view, path)
            count = len(text.splitlines())
            action = "review_compaction" if size > 200_000 or count > 2_000 else "targeted_read" if size > 50_000 or count > 500 else "within_default_budget"
            records.append({"path": path, "status": "ok", "bytes": size,
                            "lines": count, "sha256": digest, "advice": action})
        except ContextError as exc:
            records.append({"path": path, "status": "unavailable", "detail": str(exc)})
    return {"schema_version": 1, "root": view.root.as_posix(), "files": records,
            "state_issue_count": len(parsed.issues),
            "limits": "Size advice only. No completion, acceptance or safe-to-archive inference. Run Doctor separately."}


def _route_source(view: FilesystemProjectView, path: str, expected: str | None) -> tuple[str, str]:
    text, digest, _ = load_text(view, path, MAX_PAGE_BYTES, preserve_bom=path == "sdad-state.yaml")
    if expected is not None and digest != expected:
        raise ContextError(f"{path} changed. Review the current source before selecting a route.")
    if len(text.splitlines()) > MAX_PAGE_LINES:
        raise ContextError(f"{path} exceeds the route line budget. Use bounded reads.")
    return text, digest


def _route_row(index: str, intent: str) -> tuple[int, str]:
    """Accept one unambiguous row in the standard table. Never guess a custom label."""
    lines = index.splitlines()
    entries = headings(lines)
    matching = [(n, level) for n, level, title in entries if title == "Working Route"]
    if len(matching) != 1 or matching[0][1] != 2:
        raise ContextError("Expected one level-two Working Route section. Read docs/INDEX.md directly.")
    start, level = matching[0]
    end = next((n for n, depth, _ in entries if n > start and depth <= level), len(lines) + 1)
    # Don't select a commented heading or copy hidden text into a route.
    # Ignore comments in fenced examples and outside the selected section.
    in_comment = False
    table = []
    for number, line in _visible_markdown_lines(lines):
        if number >= end:
            break
        if number >= start and (in_comment or "<!--" in line or "-->" in line):
            raise ContextError("HTML comment intersects Working Route. Read docs/INDEX.md directly.")
        if number < start:
            for marker in re.finditer(r"<!--|-->", line):
                in_comment = marker[0] == "<!--"
        elif number > start and "|" in line:
            table.append((number, line))
    fallback = "Expected the standard table. Read docs/INDEX.md --heading 'Working Route'."
    if len(table) < 3 or table[0][1] != ROUTE_HEADER or table[1][1] != "| --- | --- | --- | --- |":
        raise ContextError(fallback)
    rows = {}
    for offset, (number, line) in enumerate(table[2:], 2):
        columns = [cell.strip() for cell in line.split("|")]
        if (number != table[0][0] + offset or len(columns) != 6 or columns[0] or columns[-1]
                or not all(columns[1:-1]) or columns[1] not in ROUTE_LABELS.values()
                or columns[1] in rows):
            raise ContextError(fallback)
        rows[columns[1]] = (number, line)
    if ROUTE_LABELS.get(intent) not in rows:
        raise ContextError("No exact intent row. Read docs/INDEX.md --heading 'Working Route'.")
    return rows[ROUTE_LABELS[intent]]


def select_route(view: FilesystemProjectView, intent: str, *, expected_sha256: str | None = None,
                 expected_state_sha256: str | None = None) -> dict:
    """Read two bounded inputs and return references without opening their targets."""
    state, state_sha = _route_source(view, "sdad-state.yaml", expected_state_sha256)
    parsed = inspect_state(state)
    snapshot = parsed.snapshot
    if parsed.state_version != 2 or snapshot is None or parsed.issues:
        raise ContextError("Route requires a recognized State v2 document. Inspect state and run Doctor.")
    if snapshot.validation_packet_relation() != "matched":
        raise ContextError("validation_for does not match the active packet. Review the validation plan.")
    index, index_sha = _route_source(view, "docs/INDEX.md", expected_sha256)
    line, row = _route_row(index, intent)
    result = {
        "schema_version": 1, "intent": intent, "path": "docs/INDEX.md", "sha256": index_sha,
        "line": line, "header": ROUTE_HEADER, "row": row, "state_sha256": state_sha,
        "packet": snapshot.active_packet["id"].value, "status": snapshot.active_packet["status"].value,
        "scale": snapshot.scalars["scale"].value, "execution_scope": snapshot.scalars["execution_scope"].value,
        "active_spec": snapshot.scalars["active_spec"].value,
        "owner_gates": [gate.value for gate in snapshot.owner_gates],
        "limits": "One row only. No authorization or completion inferred. Verify intent, gates and evidence.",
    }
    if intent == "resume":
        handoff = snapshot.scalar("current_handoff")
        result["current_handoff"] = handoff.value if handoff else None
    # Sequential checks detect replacements during selection, without claiming an atomic snapshot.
    _route_source(view, "docs/INDEX.md", index_sha)
    _route_source(view, "sdad-state.yaml", state_sha)
    return result


def run_cli(arguments: Sequence[str] | None = None, *, stdout: TextIO | None = None) -> int:
    output = stdout if stdout is not None else sys.stdout
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="explicit project directory")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("inspect", help="summarize active controls, the declared SPEC and handoff")
    route = sub.add_parser("route", allow_abbrev=False, help="select one explicit State v2 Working Route row")
    route.add_argument("--intent", required=True, action="append", choices=tuple(ROUTE_LABELS))
    route.add_argument("--expect-sha256", action=_RevisionPin, help="require this revision of docs/INDEX.md")
    route.add_argument("--expect-state-sha256", action=_RevisionPin, help="require this revision of sdad-state.yaml")
    read = sub.add_parser("read", help="read a bounded UTF-8 page; no writes")
    read.add_argument("path", help="normalized relative project path")
    read.add_argument("--heading", help="one exact Markdown ATX heading, without #")
    read.add_argument("--start", type=int, help="one-based file line, inside the selected section")
    read.add_argument("--lines", type=int, default=100)
    read.add_argument("--expect-sha256", action=_RevisionPin, help="refuse to combine different source revisions")
    args = parser.parse_args(arguments)
    if args.command == "route" and len(args.intent) != 1:
        route.error("select exactly one --intent")
    try:
        view = FilesystemProjectView(Path(args.root).expanduser())
        if args.command == "route":
            payload = select_route(view, args.intent[0], expected_sha256=args.expect_sha256,
                                   expected_state_sha256=args.expect_state_sha256)
            encoding = (getattr(output, "encoding", None) or "utf-8").lower()
            escape = encoding not in {"utf-8", "utf8", "utf-8-sig"}
            rendered = json.dumps(payload, ensure_ascii=escape, separators=(",", ":")) + "\n"
            try:
                size = len(rendered.encode("utf-8"))
            except UnicodeEncodeError as exc:
                raise ContextError("Invalid Unicode in the route output. Check the state and INDEX.") from exc
            if size > MAX_ROUTE_BYTES:
                raise ContextError("Route output exceeds 4096 bytes. Read the original state and INDEX sections.")
            output.write(rendered)
            return 0
        payload = inventory(view) if args.command == "inspect" else read_page(
            view, args.path, start=args.start, count=args.lines, heading=args.heading,
            expected_sha256=args.expect_sha256)
    except (ContextError, DiagnosticError) as exc:
        output.write(json.dumps({"schema_version": 1, "error": str(exc)}, ensure_ascii=False) + "\n")
        return 2
    output.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(run_cli())
