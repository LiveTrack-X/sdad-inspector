from __future__ import annotations

from unittest.mock import patch

from sdad_inspector.errors import BoundedReadError
from sdad_inspector.rule5 import extract_rule5_candidates
from sdad_inspector.snapshot import inspect_project
from sdad_inspector.state import load_control_state, load_live_documents, peek_control_paths
from test_core import WorkspaceCase, tree_fingerprint


class LedgerIntegrityTests(WorkspaceCase):
    def test_v1_legacy_packet_ids_remain_visible(self):
        self.write_state(version=1)
        for packet in ("_release", "v" * 65):
            with self.subTest(packet=packet):
                ledger = self.ledger(f"- [ ] [packet:{packet}] Check",
                                     f"- [High] [packet:{packet}] Problem")
                self.assertEqual(ledger["todo_open"], 1)
                self.assertEqual(ledger["review_findings_open"], 1)

    def test_missing_readiness_is_an_incomplete_count(self):
        for text in ("## Active Work\n", "## Release / Production Readiness\n", "## Active Work\n## Active Work\n"):
            with self.subTest(text=text):
                (self.project / "docs/TODO-Open-Items.md").write_text(text, encoding="utf-8")
                self.assertFalse(load_control_state(self.project)[0]["ledger"]["todo_complete"])

    def test_repeated_finding_ids_do_not_alias_different_proposals(self):
        self.ledger("", "- [High] [packet:CORE-1] [FIND-A] First\n## Active Findings\n"
                    "- [High] [packet:CORE-1] [FIND-A] Second")
        rows = extract_rule5_candidates(self.project)["candidates"]
        self.assertEqual([item["finding_id"] for item in rows], ["FIND-A", "FIND-A"])
        self.assertNotEqual(rows[0]["candidate_id"], rows[1]["candidate_id"])

    def ledger(self, todo, findings):
        (self.project / "docs/TODO-Open-Items.md").write_text(
            "## Active Work\n" + todo + "\n## Release / Production Readiness\n", encoding="utf-8")
        (self.project / "review-findings.md").write_text(
            "## Active Findings\n" + findings + "\n## Recently Closed\n", encoding="utf-8")
        return load_control_state(self.project)[0]["ledger"]

    def test_noncanonical_records_cannot_create_a_confirmed_zero(self):
        for bullet in (" - ", "* ", "+ ", "-\t", "1. ", "-  "):
            with self.subTest(bullet=bullet):
                summary = self.ledger(bullet + "[ ] [packet:CORE-1] Check CSV",
                                      bullet + "[Critical] [packet:CORE-1] Lost CSV")
                self.assertFalse(summary["todo_complete"])
                self.assertFalse(summary["review_findings_complete"])

    def test_peer_parent_fences_and_unclassified_findings(self):
        for boundary in ("# History", " ## History", "## History", "##\tHistory"):
            with self.subTest(boundary=boundary):
                summary = self.ledger(
                    "### Child\n- [ ] [packet:CORE-1] Current\n  - Lane: editor\n"
                    "~~~md\n## History\n- [ ] [packet:CORE-1] Example\n~~~\n"
                    + boundary + "\n- [ ] [packet:CORE-1] Old",
                    "- [packet:CORE-1] Unclassified\n- [High] [packet:CORE-1] [FIND-ONE] Actual\n"
                    "  - Lane: editor\n~~~md\n- [Critical] [packet:CORE-1] [FIND-DEMO] Demo\n~~~\n"
                    + boundary + "\n- [Critical] [packet:CORE-1] [FIND-OLD] Old")
                self.assertTrue(summary["todo_complete"])
                self.assertTrue(summary["review_findings_complete"])
                self.assertEqual(summary["todo_open"], 1)
                self.assertEqual(summary["review_findings_open"], 2)
                self.assertEqual(summary["review_findings_by_severity"]["Critical"], 0)
                before = tree_fingerprint(self.project)
                candidates = extract_rule5_candidates(self.project)["candidates"]
                self.assertEqual([row["candidate_id"] for row in candidates], ["R5-FIND-ONE"])
                self.assertEqual(tree_fingerprint(self.project), before)

    def test_second_active_section_and_readiness_are_not_lost(self):
        summary = self.ledger(
            "## Archive\n## Active Work\n- [ ] [packet:CORE-1] Current\n"
            "## Release / Production Readiness\n- [ ] [packet:CORE-1] Another",
            "## Archive\n## Active Findings\n- [Critical] [packet:CORE-1] Lost CSV")
        self.assertEqual(summary["todo_open"], 2)
        self.assertEqual(summary["review_findings_by_severity"]["Critical"], 1)

    def test_state_cannot_be_replaced_between_parse_and_evidence(self):
        def replace_on_spec(path):
            if path == "sdad-state.yaml":
                return
            self.write_state(active_spec="SPEC/second.md")

        with self.assertRaises(BoundedReadError):
            load_control_state(self.project, observer=replace_on_spec)

    def test_changed_routes_between_discovery_and_first_fingerprint_are_stale(self):
        def switch(root):
            previous = peek_control_paths(root)
            (root / "SPEC/second.md").write_text("# Revised\n", encoding="utf-8")
            self.write_state(active_spec="SPEC/second.md")
            return previous

        with patch("sdad_inspector.protocols._peek_control_paths", side_effect=switch):
            snapshot = inspect_project(self.project, self.engine, _engine_info=self.engine_info)
        self.assertEqual(snapshot["inspection_status"], "stale")
        self.assertFalse(snapshot["integrity"]["control_files_unchanged_during_inspection"])

    def test_documents_reject_a_changed_state_during_assembly(self):
        from sdad_inspector import state as module
        read = module.read_bounded_text_preview
        def swap(root, name, **kw):
            item = read(root, name, **kw)
            if name == "sdad-state.yaml":
                self.write_state(active_spec="SPEC/later.md")
            return item
        with patch.object(module, "read_bounded_text_preview", side_effect=swap):
            with self.assertRaises(BoundedReadError):
                load_live_documents(self.project)
