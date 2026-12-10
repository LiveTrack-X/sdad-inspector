from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO
from pathlib import Path

from sdad_inspector.engine import RELEASE_COMMITS, RELEASE_TREE_SHA256, SUPPORTED_DOCTOR_VERSIONS
from sdad_inspector.snapshot import inspect_project


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_sdad_compatibility.py"
SPEC = importlib.util.spec_from_file_location("validate_sdad_compatibility", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load {SCRIPT}")
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def project_contents(root: Path) -> dict[Path, bytes | None]:
    return {path.relative_to(root): path.read_bytes() if path.is_file() else None
            for path in root.rglob("*")}


class SdadCompatibilityContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = json.loads(MODULE.MANIFEST_PATH.read_text(encoding="utf-8"))

    def fixture_paths(self) -> list[Path]:
        return [
            ROOT / report["path"]
            for group in ("releases", "candidates")
            for release in self.manifest[group].values()
            for report in release["reports"]
        ]

    def test_manifest_has_exact_release_and_scenario_sets(self) -> None:
        self.assertEqual(set(self.manifest["releases"]), set(MODULE.RELEASES))
        self.assertEqual(set(self.manifest["candidates"]), set(MODULE.CANDIDATES))
        sources = {**MODULE.RELEASES, **MODULE.CANDIDATES}
        self.assertEqual(set(sources), set(SUPPORTED_DOCTOR_VERSIONS))
        self.assertEqual(set(RELEASE_TREE_SHA256), set(SUPPORTED_DOCTOR_VERSIONS))
        self.assertEqual(
            {version: source["commit"] for version, source in sources.items()},
            RELEASE_COMMITS,
        )
        for release in self.manifest["releases"].values():
            self.assertEqual(
                {report["scenario"] for report in release["reports"]},
                set(MODULE.SCENARIOS),
            )

    def test_frozen_manifest_and_reports_validate(self) -> None:
        self.assertEqual(MODULE.validate_manifest(), 22)

    def test_validation_is_read_only_for_golden_files(self) -> None:
        paths = [MODULE.MANIFEST_PATH, *self.fixture_paths()]
        before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
        self.assertEqual(MODULE.validate_manifest(), 22)
        after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
        self.assertEqual(after, before)

    def test_cli_success_is_machine_readable_and_bounded(self) -> None:
        output = StringIO()
        with redirect_stdout(output):
            code = MODULE.main([])
        self.assertEqual(code, 0)
        self.assertEqual(
            output.getvalue(),
            "SDAD compatibility contract OK: 4 releases, 1 source candidate, 22 normalized reports.\n",
        )

    def test_rescan_after_restoring_todo_heading_by_project_owner(self) -> None:
        runtime = ROOT / "sdad_inspector/bundled_engine"
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            shutil.copytree(ROOT / "tests/fixture-projects/state-v2", project)
            state = project / "sdad-state.yaml"
            state.write_text(
                state.read_text(encoding="utf-8").replace(MODULE.CAPTURE_DATE, date.today().isoformat()),
                encoding="utf-8",
            )
            todo = project / MODULE.TODO_PATH
            original = todo.read_bytes()
            without_heading = todo.read_text(encoding="utf-8").replace("## Active Work\n", "", 1)
            todo.write_text(without_heading, encoding="utf-8")

            def inspect_read_only() -> dict:
                before = project_contents(project)
                snapshot = inspect_project(project, runtime, strict=True)
                self.assertEqual(project_contents(project), before)
                self.assertTrue(snapshot["integrity"]["control_files_unchanged_during_inspection"])
                return snapshot

            warning = inspect_read_only()
            self.assertEqual(warning["contracts"]["doctor_version"], "3.3.0")
            self.assertEqual(warning["doctor"]["exit_code"], 1)
            self.assertEqual(warning["doctor"]["summary"], {"errors": 0, "warnings": 1})
            self.assertEqual(warning["doctor"]["findings"], warning["evidence"]["doctor_report"]["findings"])
            self.assertEqual(warning["doctor"]["findings"][0]["evidence"], "Missing required TODO headings: ## Active Work")

            todo.write_bytes(original)
            recovered = inspect_read_only()
            self.assertNotEqual(recovered["inspection_id"], warning["inspection_id"])
            self.assertEqual(recovered["doctor"]["exit_code"], 0)
            self.assertEqual(recovered["doctor"]["summary"], {"errors": 0, "warnings": 0})
            self.assertEqual(recovered["doctor"]["findings"], [])


if __name__ == "__main__":
    unittest.main()
