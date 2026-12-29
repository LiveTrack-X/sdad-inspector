from __future__ import annotations

from .interactions import project_interactions

import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import yaml

from .errors import BoundedReadError, InspectorError, UnsupportedContractError
from .ledger import open_records
from .paths import (
    file_metadata,
    read_bounded_text,
    read_bounded_text_preview,
    safe_project_path,
)

SUPPORTED_STATE_SCHEMAS = (1, 2)
V2_PACKET_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_PACKET_ROW = rf"\[packet:{V2_PACKET_ID.pattern}\] \S(?:.*\S)?"
_TODO_PATTERN = re.compile(r"- \[(?: |(?P<closed>[xX]))\] " + _PACKET_ROW)
_FINDING_PATTERN = re.compile(
    r"- (?P<closed>\[[xX]\] )?(?:\[(?P<severity>Critical|High|Medium|Low)\] )?" + _PACKET_ROW
)
_LEGACY_TODO = re.compile(r"- \[ \] \[packet:[A-Za-z0-9._-]+\] .+")
_LEGACY_FINDING = re.compile(r"- \[(Critical|High|Medium|Low)\] \[packet:[A-Za-z0-9._-]+\] .+")
ReadObserver = Callable[[str], None]


def _observe(observer: ReadObserver | None, relative: str) -> None:
    if observer is not None:
        observer(relative)


def _mapping(value: Any, *, field: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BoundedReadError(f"State field {field} must be a mapping.")
    return value


def _string(value: Any, *, field: str, optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise BoundedReadError(f"State field {field} must be a non-empty string.")
    return value


def _string_list(value: Any, *, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise BoundedReadError(f"State field {field} must be a string list.")
    return list(value)


def _mapping_nodes(node: yaml.Node | None) -> dict[str, yaml.Node]:
    if not isinstance(node, yaml.MappingNode):
        return {}
    return {key.value: value for key, value in node.value if isinstance(key, yaml.ScalarNode)}


def _read_state_document(text: str, *, unique_controls: bool = False) -> Any:
    loader = yaml.SafeLoader(text)
    try:
        document = loader.get_single_node()
        if document is None:
            return None
        fields = _mapping_nodes(document)
        version = fields.get("version")
        if isinstance(version, yaml.ScalarNode) and version.tag == "tag:yaml.org,2002:int" and version.value == "2":
            # Protocol IDs are lexical. Preserve 001, TRUE and date-like IDs before
            # SafeLoader converts them. Leave explicit tags and anchors untouched.
            packet = _mapping_nodes(fields.get("active_packet"))
            # PyYAML otherwise keeps the last duplicate. A comparison cannot
            # select a SPEC, receipt route or packet from ambiguous declarations.
            if unique_controls:
                for node, mapping in ((document, fields), (fields.get("active_packet"), packet)):
                    if isinstance(node, yaml.MappingNode) and len(mapping) != len(node.value):
                        raise ValueError("Ambiguous State v2 control keys")
            for node in (packet.get("id"), fields.get("validation_for")):
                if (isinstance(node, yaml.ScalarNode)
                        and V2_PACKET_ID.fullmatch(node.value)
                        and text[node.start_mark.index:node.end_mark.index] == node.value):
                    node.tag = loader.DEFAULT_SCALAR_TAG
        return loader.construct_document(document)
    finally:
        loader.dispose()


def _load_yaml(text: str, *, unique_controls: bool = False) -> dict[str, Any]:
    try:
        value = _read_state_document(text, unique_controls=unique_controls)
    except (yaml.YAMLError, ValueError) as exc:
        raise BoundedReadError("sdad-state.yaml is malformed YAML.") from exc
    return _mapping(value, field="root")


def peek_control_paths(root: Path) -> list[str]:
    paths = ["sdad-state.yaml", "docs/TODO-Open-Items.md", "review-findings.md"]
    text = read_bounded_text(
        root, "sdad-state.yaml", purpose="SDAD state", required=False
    )
    if text is None:
        return paths
    try:
        state = _load_yaml(text)
    except BoundedReadError:
        return paths
    for key in ("active_spec", "current_handoff"):
        value = state.get(key)
        if isinstance(value, str) and value.strip():
            try:
                safe_project_path(root, value, purpose=key, must_exist=False)
            except Exception:
                continue
            paths.append(value)
    return paths


def _legacy_rows(text: str | None, heading: str, pattern: re.Pattern[str]) -> list[re.Match[str]]:
    rows = []
    active = False
    for line in (text or "").splitlines():
        if line == heading:
            active = True
        elif active and line.startswith("## "):
            break
        elif active and (match := pattern.match(line)):
            rows.append(match)
    return rows


def _ledger_summary(root: Path, observer: ReadObserver | None = None, *, version: int = 2) -> dict[str, Any]:
    def ledger_text(path: str) -> tuple[str | None, bool]:
        _observe(observer, path)
        try:
            content, truncated = read_bounded_text_preview(root, path, purpose="active ledger", required=False)
            return content, content is not None and not truncated
        except BoundedReadError:
            return None, False

    todo_text, todo_complete = ledger_text("docs/TODO-Open-Items.md")
    findings_text, findings_complete = ledger_text("review-findings.md")
    severity = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    if version == 1:
        # V1 has no v2 ID-length or first-character restriction.
        todos = _legacy_rows(todo_text, "## Active Work", _LEGACY_TODO)
        findings = _legacy_rows(findings_text, "## Active Findings", _LEGACY_FINDING)
        for match in findings:
            severity[match[1]] += 1
    else:
        todos, todo_valid = open_records(
            todo_text, ("## Active Work", "## Release / Production Readiness"), _TODO_PATTERN
        )
        findings, findings_valid = open_records(findings_text, ("## Active Findings",), _FINDING_PATTERN)
        todo_complete = todo_complete and todo_valid
        findings_complete = findings_complete and findings_valid
        for match in findings:
            if match["severity"]:
                severity[match["severity"]] += 1
    return {
        "todo_open": len(todos),
        "review_findings_open": len(findings),
        "review_findings_by_severity": severity,
        # Existing numeric fields remain observed prefix counts. A false flag
        # means they are not complete totals and must not be presented as such.
        "todo_complete": todo_complete,
        "review_findings_complete": findings_complete,
    }


def load_control_state(
    root: Path,
    *,
    observer: ReadObserver | None = None,
) -> tuple[dict[str, Any], dict[str, dict[str, object]]]:
    _observe(observer, "sdad-state.yaml")
    text = read_bounded_text(
        root, "sdad-state.yaml", purpose="SDAD state", required=False
    )
    if text is None:
        state = {
            "available": False,
            "schema_version": None,
            "active_spec": None,
            "active_packet": None,
            "validation_for": None,
            "validation": [],
            "owner_gates": [],
            "routed_docs": [],
            "current_handoff": None,
            "ledger": _ledger_summary(root, observer),
        }
        return state, {"sdad-state.yaml": file_metadata(root, "sdad-state.yaml")}

    raw = _load_yaml(text)
    version = raw.get("version")
    if type(version) is not int or version not in SUPPORTED_STATE_SCHEMAS:
        raise UnsupportedContractError(
            "This SDAD state schema is not supported.",
            details={"observed": version, "supported": list(SUPPORTED_STATE_SCHEMAS)},
        )
    packet = _mapping(raw.get("active_packet"), field="active_packet")
    active_packet = {
        "id": _string(packet.get("id"), field="active_packet.id"),
        "objective": _string(packet.get("objective"), field="active_packet.objective"),
        "status": _string(packet.get("status"), field="active_packet.status"),
    }
    active_spec = _string(raw.get("active_spec"), field="active_spec")
    assert active_spec is not None
    active_spec_path = safe_project_path(
        root, active_spec, purpose="active SPEC", must_exist=False
    )
    handoff = _string(raw.get("current_handoff"), field="current_handoff", optional=True)
    handoff_status: dict[str, Any]
    if handoff:
        handoff_path = safe_project_path(
            root, handoff, purpose="current handoff", must_exist=False
        )
        handoff_status = {
            "path": handoff,
            "declared": True,
            "exists": handoff_path.is_file(),
        }
    else:
        handoff_status = {"path": None, "declared": False, "exists": False}

    validation_raw = raw.get("validation")
    if validation_raw is None:
        validation_raw = []
    if not isinstance(validation_raw, list):
        raise BoundedReadError("State field validation must be a list.")
    validation: list[dict[str, str]] = []
    for index, item in enumerate(validation_raw):
        record = _mapping(item, field=f"validation[{index}]")
        command = _string(record.get("command"), field=f"validation[{index}].command")
        proves = _string(record.get("proves"), field=f"validation[{index}].proves")
        assert command is not None and proves is not None
        validation.append({"command": command, "proves": proves, "executed": False})

    evidence: dict[str, dict[str, object]] = {}
    for evidence_path in (
        active_spec,
        "docs/TODO-Open-Items.md",
        "review-findings.md",
    ):
        _observe(observer, evidence_path)
        evidence[evidence_path] = file_metadata(root, evidence_path)
    if handoff:
        _observe(observer, handoff)
        evidence[handoff] = file_metadata(root, handoff)

    state = {
        "available": True,
        "schema_version": version,
        "updated": str(raw.get("updated")) if raw.get("updated") is not None else None,
        "scale": raw.get("scale"),
        "execution_scope": raw.get("execution_scope") if version == 2 else None,
        "legacy_controls": {
            "intensity": raw.get("intensity") if version == 1 else None,
            "autonomy": raw.get("autonomy") if version == 1 else None,
        },
        "active_spec": {
            "path": active_spec,
            "exists": active_spec_path.is_file(),
        },
        "active_packet": active_packet,
        "validation_for": _string(raw.get("validation_for"), field="validation_for", optional=True)
        if version == 2 else None,
        "validation": validation,
        "owner_gates": _string_list(raw.get("owner_gates"), field="owner_gates"),
        "routed_docs": _string_list(raw.get("routed_docs"), field="routed_docs"),
        "current_handoff": handoff_status,
        "ledger": _ledger_summary(root, observer, version=version),
    }
    # Bind the references and the reported digest to the very same input.
    metadata = file_metadata(root, "sdad-state.yaml")
    if metadata.get("sha256") != hashlib.sha256(text.encode("utf-8")).hexdigest():
        raise BoundedReadError("State changed during inspection. Refresh the project.")
    evidence["sdad-state.yaml"] = metadata
    return state, evidence


def load_live_documents(root: Path) -> dict[str, Any]:
    """Read state and declared evidence documents through existing path budgets."""

    state, evidence = load_control_state(root)
    roles: dict[str, list[str]] = {
        "sdad-state.yaml": ["state"],
        "docs/TODO-Open-Items.md": ["todo"],
        "review-findings.md": ["findings"],
    }
    active_spec = state.get("active_spec") or {}
    if isinstance(active_spec.get("path"), str):
        roles.setdefault(active_spec["path"], []).append("active_spec")
    handoff = state.get("current_handoff") or {}
    if handoff.get("declared") and isinstance(handoff.get("path"), str):
        roles.setdefault(handoff["path"], []).append("current_handoff")
    for routed in state.get("routed_docs") or []:
        if isinstance(routed, str) and routed.casefold().endswith(".md"):
            roles.setdefault(routed, []).append("routed")

    documents: list[dict[str, Any]] = []
    items = list(roles.items())
    truncated = len(items) > 30
    for relative, document_roles in items[:30]:
        try:
            content, content_truncated = read_bounded_text_preview(
                root,
                relative,
                purpose="live evidence document",
                required=False,
            )
            metadata = file_metadata(root, relative)
            if content is not None and not content_truncated:
                if hashlib.sha256(content.encode("utf-8")).hexdigest() != metadata.get("sha256"):
                    raise BoundedReadError("Document changed while reading. Refresh the project.")
            documents.append(
                {
                    **metadata,
                    "project_root": str(root),
                    "roles": document_roles,
                    "content": content,
                    "truncated": content_truncated,
                    "error": None,
                }
            )
        except InspectorError as exc:
            documents.append(
                {
                    "path": relative,
                    "project_root": str(root),
                    "exists": False,
                    "roles": document_roles,
                    "content": None,
                    "truncated": False,
                    "error": {"code": exc.code, "message": exc.message},
                }
            )
    # A new packet must not inherit documents selected by the previous state.
    if (documents[0].get("error") or
            file_metadata(root, "sdad-state.yaml") != evidence["sdad-state.yaml"]):
        raise BoundedReadError("State changed while loading documents. Refresh the project.")
    read_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    return {
        "project_root": str(root), "read_at": read_at,
        "documents": documents, "truncated": truncated,
        "interactions": project_interactions(documents, packet=(state.get("active_packet") or {}).get("id"),
            project_root=str(root), read_at=read_at, truncated=truncated),
    }
