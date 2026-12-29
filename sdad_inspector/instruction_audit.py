"""On-demand inspection of one installed agent adapter with the selected SDAD engine."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import EngineInfo, _engine_argv, _run, probe_engine
from .errors import InspectorError, UnsupportedContractError
from .paths import read_bounded_text, safe_project_path
from .protocols import DEFAULT_PROTOCOL_ADAPTER_ID, ProtocolAdapter


ADAPTER_PATHS = frozenset({
    "AGENTS.md",
    "CLAUDE.md",
    ".claude/rules/sdad.md",
    "GEMINI.md",
    ".agents/rules/sdad.md",
    ".agent/rules/sdad.md",
    "AI-SESSION-INSTRUCTIONS.md",
    ".github/copilot-instructions.md",
    ".cursor/rules/spec-driven-ai-development.mdc",
    ".windsurf/rules/sdad.md",
    ".clinerules/sdad.md",
})

_OVERLAP_GROUPS = (
    ("AGENTS.md", "GEMINI.md", ".agents/rules/sdad.md", ".agent/rules/sdad.md"),
    ("CLAUDE.md", ".claude/rules/sdad.md"),
)


class InstructionAuditError(InspectorError):
    code = "instruction_audit_unavailable"


class MissingAdapterError(InstructionAuditError):
    code = "instruction_audit_missing"


class AuditProjectChangedError(InstructionAuditError):
    code = "instruction_audit_project"


def _project_rules_status(text: str | None) -> str:
    if not text:
        return "absent"
    lines = text.replace("\r\n", "\n").splitlines()
    starts = [i for i, line in enumerate(lines) if line == "<!-- project-rules:start -->"]
    ends = [i for i, line in enumerate(lines) if line == "<!-- project-rules:end -->"]
    if not starts and not ends:
        return "absent"
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        return "malformed"
    inner = [line for line in lines[starts[0] + 1 : ends[0]] if line.strip()]
    return "preserved" if inner else "empty"


def _overlapping_rule_files(root: Path, selected_path: str) -> list[str]:
    overlaps: set[str] = set()
    for group in _OVERLAP_GROUPS:
        if selected_path not in group:
            continue
        present: list[str] = []
        for candidate in group:
            try:
                resolved = safe_project_path(root, candidate, purpose="Agent instruction", must_exist=False)
            except InspectorError:
                continue
            if resolved.is_file() and not resolved.is_symlink():
                present.append(candidate)
        if len(present) > 1:
            overlaps.update(present)
    return sorted(overlaps)


def audit_instruction(root: Path, engine: EngineInfo, adapter: ProtocolAdapter,
                      path: object, *, timeout: float) -> dict[str, Any]:
    if adapter.descriptor.adapter_id != DEFAULT_PROTOCOL_ADAPTER_ID or engine.doctor_version not in {"3.3.0", "3.3.1", "3.3.2"}:
        raise UnsupportedContractError("This adapter and engine do not provide the 3.3 instruction audit.")
    if not isinstance(path, str) or path not in ADAPTER_PATHS:
        raise InstructionAuditError("Choose one supported project instruction file.")
    selected = safe_project_path(root, path, purpose="Agent instruction")
    if not selected.exists():
        raise MissingAdapterError("The selected instruction file does not exist in this project.")
    selected = safe_project_path(root, path, purpose="Agent instruction", must_exist=True)

    current = probe_engine(engine.checkout, timeout=timeout)
    if current != engine:
        raise InstructionAuditError("The selected engine changed. Reopen the project before auditing.")
    script = Path(engine.checkout) / "scripts" / "sdad.py"
    result = _run(_engine_argv(script, "instruction-audit", str(selected), "--json"), timeout=timeout)
    if result.returncode:
        raise InstructionAuditError("The engine could not audit this file. It must be UTF-8 Markdown within 50,000 bytes.")
    try:
        report = json.loads(result.stdout)
    except ValueError as exc:
        raise InstructionAuditError("The engine returned an unreadable instruction audit.") from exc
    if (not isinstance(report, dict) or report.get("advisory_only") is not True or report.get("schema_version") != 1
            or report.get("path") != selected.as_posix()):
        raise InstructionAuditError("The engine returned an unsupported instruction audit.")
    content = read_bounded_text(root, path, purpose="Agent instruction", required=False)
    return {
        **report,
        "path": path,
        "project_root": str(root),
        "project_rules_status": _project_rules_status(content),
        "overlapping_rule_files": _overlapping_rule_files(root, path),
    }
