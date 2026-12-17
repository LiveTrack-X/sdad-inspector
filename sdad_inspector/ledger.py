"""Read-only Markdown ledger sections for Inspector summaries and Rule 5."""
from __future__ import annotations

import re
from collections.abc import Iterator

_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_PEER_OR_PARENT = re.compile(r"^ {0,3}#{1,2}(?=[ \t]|$)")
_RECORD = re.compile(
    r"^ {0,3}(?:[-+*]|[0-9]{1,9}[.)])[ \t]+"
    r"\[(?:[ xX]\]|(?:Critical|High|Medium|Low)\]|packet[ \t]*[:=])",
    re.IGNORECASE,
)


def active_sections(text: str | None, headings: tuple[str, ...]) -> Iterator[tuple[str, list[str]]]:
    """Mirror State v2's exact active headings, including repeated sections."""
    section: tuple[str, list[str]] | None = None
    fence = ""
    for line in (text or "").splitlines():
        marker = _FENCE.match(line)
        if fence:
            if (marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence)
                    and not marker[2].strip(" \t")):
                fence = ""
            continue
        if marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
            continue
        if _PEER_OR_PARENT.match(line):
            if section is not None:
                yield section
            section = (line, []) if line in headings else None
        elif section is not None:
            section[1].append(line)
    if section is not None:
        yield section


def open_records(text: str | None, headings: tuple[str, ...],
                 pattern: re.Pattern[str]) -> tuple[list[re.Match[str]], bool]:
    """Keep known open records, suppress exact totals for ambiguous rows."""
    rows = []
    found: set[str] = set()
    malformed = False
    for heading, section in active_sections(text, headings):
        found.add(heading)
        for line in section:
            record = pattern.fullmatch(line)
            if record:
                if record["closed"] is None:
                    rows.append(record)
            elif line.startswith("- ") or _RECORD.match(line):
                malformed = True
    return rows, found == set(headings) and not malformed
