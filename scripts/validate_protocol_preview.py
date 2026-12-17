"""Cross-check Inspector against the explicit source preview using disposable projects."""
from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sdad_inspector.engine import EngineInfo, probe_engine
from sdad_inspector.snapshot import inspect_project


def fingerprint(root: Path) -> dict[str, str | None]:
    return {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        for path in root.rglob("*")
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def compare(engine: EngineInfo, project: Path, label: str, exit_code: int) -> dict:
    before = fingerprint(project)
    runtime = Path(engine.checkout)
    snapshot = inspect_project(project, runtime, _engine_info=engine)
    require(snapshot["inspection_status"] == "completed", f"{label}: incomplete scan")
    require(snapshot["engine"]["revision"] == engine.revision, f"{label}: wrong engine")
    require(probe_engine(runtime) == engine, f"{label}: preview changed")
    run = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", str(runtime / "scripts/sdad.py"),
         "doctor", str(project), "--strict", "--compact-json", "--require-version", engine.doctor_version],
        capture_output=True, encoding="utf-8", timeout=30,
    )
    require(fingerprint(project) == before, f"{label}: project changed")
    evidence = snapshot["evidence"]
    require(run.returncode == evidence["doctor_exit_code"] == exit_code,
            f"{label}: unexpected exit codes {run.returncode}, {evidence['doctor_exit_code']}, expected {exit_code}")
    compact = json.loads(run.stdout)
    require(compact["format"] == "sdad.doctor.compact.v1", f"{label}: unknown format")
    report = dict(compact["report"], findings=[
        dict(group["finding"], line=line)
        for group in compact["finding_groups"] for line in group["lines"]
    ])
    require(report == evidence["doctor_report"], f"{label}: report fields or order changed")
    return snapshot


def validate(runtime: Path) -> None:
    engine = probe_engine(runtime)
    require(engine.trust == "pinned-source-preview", "Pass the staged source preview directory.")
    with tempfile.TemporaryDirectory() as scratch:
        project = Path(scratch) / "paired project"
        shutil.copytree(ROOT / "tests/fixture-projects/state-v2", project)
        state = project / "sdad-state.yaml"
        base = state.read_text(encoding="utf-8").replace("2026-07-15", date.today().isoformat())
        todo = "[ ] [packet:fixture-contract] Check CSV"
        finding = "[Critical] [packet:fixture-contract] Lost CSV"

        def setup(items: str = "", findings: str = "", status: str = "production_ready") -> None:
            state.write_text(base.replace("status: in_progress", f"status: {status}"), encoding="utf-8")
            (project / "docs/TODO-Open-Items.md").write_text(
                f"## Active Work\n{items}\n## Release / Production Readiness\n", encoding="utf-8")
            (project / "review-findings.md").write_text(
                f"## Active Findings\n{findings}\n## Recently Closed\n", encoding="utf-8")

        for boundary in ("# History", "## History", " ## History", "~~~md"):
            def excluded(row: str) -> str:
                if boundary == "~~~md":
                    return f"{boundary}\n- {row}\n~~~"
                return f"{boundary}\n### Child\n- {row}"

            setup(excluded(todo), excluded(finding))
            summary = compare(engine, project, boundary, 0)["state"]["ledger"]
            for key in ("todo", "review_findings"):
                require(summary[f"{key}_complete"] and summary[f"{key}_open"] == 0,
                        f"{boundary}: excluded {key} miscounted")

        malformed = "ledger.open-item-malformed-record"
        for bullet in (" - ", "* ", "+ ", "-\t"):
            for key in ("todo", "review_findings"):
                if key == "todo":
                    setup(items=bullet + todo)
                else:
                    setup(findings=bullet + finding, status="release_candidate")
                label = f"{key} {bullet!r}"
                snapshot = compare(engine, project, label, 1)
                require(not snapshot["state"]["ledger"][f"{key}_complete"], f"{label}: false zero")
                require(malformed in {f["id"] for f in snapshot["doctor"]["findings"]},
                        f"{label}: lost diagnostic")

        closed = "- [x] [packet:fixture-contract] CLI header tested\n  - Evidence: CSV test passed."
        setup(items=closed, status="software_verified")
        misplaced = compare(engine, project, "closed TODO under active work", 1)
        require("ledger.closed-todo-in-active-section" in {f["id"] for f in misplaced["doctor"]["findings"]},
                "closed TODO under active work lost its diagnostic")
        setup(items="## Recently Closed\n" + closed, status="software_verified")
        relocated = compare(engine, project, "closed TODO with evidence outside active work", 0)
        ledger = relocated["state"]["ledger"]
        require(ledger["todo_complete"] and ledger["todo_open"] == 0, "archived TODO counted as active")

        setup(items="\n".join(["- " + todo] * 25), findings="- " + finding, status="release_candidate")
        repeated = compare(engine, project, "repeated and rare", 1)
        ids = [f["id"] for f in repeated["doctor"]["findings"]]
        require(ids.count("packet.open-todo") == 25 and ids.count("packet.open-critical-finding") == 1,
                "repeated or rare findings lost")
        setup()
        state.write_text(base.replace("validation_for: fixture-contract", "validation_for: other"), encoding="utf-8")
        mismatch = compare(engine, project, "mismatch", 1)
        require("validation.packet-mismatch" in {f["id"] for f in mismatch["doctor"]["findings"]},
                "missing validation mismatch")

        setup()
        routes = []
        for idx in range(25):
            rel = f"docs/route-{idx}.md"
            (project / rel).write_text("# Route\n", encoding="utf-8")
            routes.append(f"  - {rel}")
        state.write_text(
            base.replace(
                "routed_docs:\n  - docs/TODO-Open-Items.md\n  - review-findings.md",
                "routed_docs:\n" + "\n".join(routes),
            ),
            encoding="utf-8",
        )
        over_routes = compare(engine, project, "routed_docs over budget", 1)
        require("state.routes.over-budget" in {f["id"] for f in over_routes["doctor"]["findings"]},
                "missing state.routes.over-budget")

        setup()
        original_index = (project / "docs/INDEX.md").read_text(encoding="utf-8")
        (project / "docs/INDEX.md").write_text(original_index + ("\n- historical packet banner" * 120) + "\n", encoding="utf-8")
        over_index = compare(engine, project, "INDEX router over budget", 1)
        require("index.router-over-budget" in {f["id"] for f in over_index["doctor"]["findings"]},
                "missing index.router-over-budget")
        (project / "docs/INDEX.md").write_text(original_index, encoding="utf-8")
    print(f"Paired preview OK ({engine.revision}): 18 cases, strict exit and full report parity, unchanged projects.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path, required=True)
    validate(parser.parse_args().preview)
