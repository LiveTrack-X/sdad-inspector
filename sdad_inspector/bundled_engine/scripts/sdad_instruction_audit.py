"""Read-only, line-oriented review of explicit agent instructions."""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from sdad_evidence import project_path

MAX_BYTES = 50_000
MAX_FINDINGS = 100

# Match direct instructions. Quoted text, commentary and synonyms outside these
# narrow patterns are deliberately left to the person reviewing the file.
RULES = (
    ("per-step-review", re.compile(
        r"^(?:(?:always\s+)?(?:review|verify|check)\s+(?:each|every)\s+(?:step|stage|tool call)\b"
        r"|(?:at|after|before)\s+(?:each|every)\s+(?:step|stage|tool call),?\s+(?:review|verify|check)\b"
        r"|(?:반드시\s*|무조건\s*)?(?:매\s*단계|각\s*단계|모든\s*단계|단계\s*마다)(?:마다|에서|를|에)?\s*(?:반드시\s*)?(?:검토|리뷰|검증))", re.I),
     "A routine review at each step can repeat work without identifying a distinct risk.",
     "Name the acceptance check or the risk that calls for independent review."),
    ("forced-delegation", re.compile(
        r"^(?:(?:(?:you\s+)?must|always)\s+delegate\b"
        r"|(?:always|(?:you\s+)?must)\s+assign\b.{1,65}\bto\s+(?:an?\s+)?(?:sub[- ]?agent|specialist)\b"
        r"|delegate\s+(?:all|every|each)\s+(?:task|request|investigation)\b"
        r"|(?:항상|반드시|무조건|모든\s*작업을|매\s*작업을).{0,40}(?:서브\s*에이전트|하위\s*에이전트|전문가).{0,25}(?:위임|할당|맡))", re.I),
     "Mandatory delegation can make two agents collect the same context.",
     "Delegate independent work or work that benefits from separate context."),
    ("vague-recheck", re.compile(
        r"^(?:(?:always\s+)?(?:double[- ]check|recheck)\s+(?:your|the)\s+(?:work|answer|result)s?"
        r"|(?:작업(?:이|을)?\s*(?:끝나면|마치면|완료하면)\s*)?(?:(?:반드시|항상)\s*)?"
        r"(?:(?:결과|작업)(?:를|을)?\s*)?다시\s*(?:한\s*번\s*)?확인(?:해(?:라|요|주세요)?|하라|하세요|한다)?)"
        r"\s*[.!。]?$", re.I),
     "The instruction leaves the expected result and the evidence unspecified.",
     "State what observable result would satisfy the task and how to check it."),
    ("reasoning-transcript", re.compile(
        r"^(?:(?:always\s+)?(?:show|print|write out|output|reveal)\s+(?:your\s+)?"
        r"(?:full\s+|entire\s+)?(?:chain[- ]of[- ]thought|internal reasoning|step[- ]by[- ]step reasoning)\b"
        r"|(?:(?:내부|전체|단계별)\s*)?(?:사고|생각)\s*과정(?:을|의)?\s*(?:단계별로\s*|모두\s*)?(?:출력|공개|기록|보여))", re.I),
     "A reasoning transcript does not demonstrate that the result satisfies the task.",
     "Ask for the decision, relevant assumptions and supporting evidence."),
)

FENCE = re.compile(r"^ {0,3}(~~~+|\x60{3,})(.*)$")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.+)$")
EXAMPLE = re.compile(r"^(?:examples?\b|counterexamples?\b|anti[- ]patterns?\b|예시|예제|반례|안티\s*패턴)", re.I)
QUALIFIED = re.compile(
    r"\b(?:if|when|unless|except|only|never|not|avoid)\b|"
    r"경우|때(?:만|에는|는|에)?(?:\s|[.,]|$)|하면|하지\s*(?:마|말|않)|하지는\s*않|필요시", re.I
)
EMPHASIS = re.compile(r"(\*\*|__)(?=\S)(.+?)\1")


def _prose_lines(source: str):
    fence = ""
    example_level = 0
    lines = source.splitlines()
    frontmatter = (len(lines) > 1 and lines[0] == "---"
                   and re.match(r"^[\w-]+\s*:", lines[1]) is not None
                   and any(line in {"---", "..."} for line in lines[2:]))
    for number, line in enumerate(lines, 1):
        if frontmatter:
            if number > 1 and line.strip() in {"---", "..."}:
                frontmatter = False
            continue
        marker = FENCE.match(line)
        if marker:
            token, tail = marker.groups()
            if not fence:
                fence = token
            elif token.startswith(fence) and not tail.strip():
                fence = ""
            continue
        if fence or line.startswith(("    ", "\t")):
            continue
        heading = HEADING.match(line)
        if heading:
            level = len(heading[1])
            if not example_level or level <= example_level:
                example_level = level if EXAMPLE.match(heading[2]) else 0
            continue
        if example_level:
            continue
        instruction = re.sub(r"^\s*(?:[-+*]|\d+[.)])\s+", "", line).strip()
        instruction = EMPHASIS.sub(r"\2", instruction)
        # "When the task is complete" applies to every task. A directive to
        # recheck only after a particular failure remains conditional.
        qualifiers = re.sub(r"^작업(?:이|을)?\s*(?:끝나면|마치면|완료하면)\s*", "", instruction)
        if not QUALIFIED.search(qualifiers):
            yield number, instruction


def _read_input(path: Path) -> str:
    if path.suffix.lower() not in {".md", ".mdc"} or ".." in path.parts:
        raise ValueError("Choose a local .md or .mdc file without parent traversal.")
    path = path.absolute()
    private_names = {".ssh", ".aws", ".gnupg", "secrets", "credentials", "cookies", "private-key"}
    if path.drive.startswith("\\\\") or any(
        part.casefold() in private_names or Path(part).stem.casefold() in private_names
        for part in path.parts
    ):
        raise ValueError("Network and sensitive paths are unsupported.")
    root = Path(path.anchor)
    selected = project_path(root, path.relative_to(root).as_posix())
    prior = selected.stat()
    if prior.st_size > MAX_BYTES:
        raise ValueError(f"Instruction file exceeds {MAX_BYTES} bytes.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(selected, flags | getattr(os, "O_BINARY", 0)), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or opened.st_nlink != 1 or not os.path.samestat(prior, opened):
            raise ValueError("The selected instruction file changed before reading.")
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"Instruction file exceeds {MAX_BYTES} bytes.")
    if b"\x00" in data:
        raise ValueError("Expected UTF-8 Markdown text.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Expected UTF-8 Markdown text.") from exc


def audit_file(path: Path) -> dict:
    findings = []
    count = 0
    for number, line in _prose_lines(_read_input(path)):
        for name, pattern, reason, suggestion in RULES:
            if pattern.search(line):
                count += 1
                if len(findings) < MAX_FINDINGS:
                    findings.append({"line": number, "rule": name, "reason": reason, "suggestion": suggestion})
                break
    return {"schema_version": 1, "advisory_only": True, "path": path.as_posix(),
            "finding_count": count, "findings": findings, "truncated": count > len(findings)}


def render_advisory(report: dict) -> str:
    lines = [f"Instruction audit (advisory only): {report['path']}"]
    for finding in report["findings"]:
        lines.extend([f"Line {finding['line']} [{finding['rule']}] {finding['reason']}",
                      f"  Suggestion: {finding['suggestion']}"])
    lines.append(f"{report['finding_count']} candidate(s) for review.")
    if report["truncated"]:
        lines.append(f"Showing the first {MAX_FINDINGS} candidates.")
    return "\n".join(lines) + "\n"
