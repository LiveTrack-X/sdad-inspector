"""On-demand inspection of one installed agent adapter with the selected SDAD engine."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import EngineInfo, _engine_argv, _run, probe_engine
from .errors import InspectorError, UnsupportedContractError
from .paths import safe_project_path
from .protocols import DEFAULT_PROTOCOL_ADAPTER_ID, ProtocolAdapter


ADAPTER_PATHS = frozenset({
    "AGENTS.md", "CLAUDE.md", "GEMINI.md", "AI-SESSION-INSTRUCTIONS.md",
    ".github/copilot-instructions.md", ".cursor/rules/spec-driven-ai-development.mdc",
})


class InstructionAuditError(InspectorError):
    code = "instruction_audit_unavailable"


class MissingAdapterError(InstructionAuditError):
    code = "instruction_audit_missing"


class AuditProjectChangedError(InstructionAuditError):
    code = "instruction_audit_project"


def audit_instruction(root: Path, engine: EngineInfo, adapter: ProtocolAdapter,
                      path: object, *, timeout: float) -> dict[str, Any]:
    if adapter.descriptor.adapter_id != DEFAULT_PROTOCOL_ADAPTER_ID or engine.doctor_version != "3.3.0":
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
    return {**report, "path": path, "project_root": str(root)}
