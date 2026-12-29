"""An evaluated receipt remains a read-only observation, not an approval."""
from __future__ import annotations

import hashlib
import json
from unittest.mock import patch

from sdad_inspector import receipts
from test_core import WorkspaceCase, tree_fingerprint
from test_receipts import fixture_receipt


def identity(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


class SelectedEvaluationTests(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.write_state(active_spec="criteria.md")
        self.state = self.project / "sdad-state.yaml"
        self.state.write_bytes(self.state.read_bytes() + b"  - receipt.json\n")
        self.spec = self.project / "criteria.md"
        self.spec.write_text("## Completion Criteria\n- [eval:P99] Keep every row | ms <= 90 | lost = 0\n",
                             encoding="utf-8")
        self.log = self.project / "receipt.json.log"
        self.log.write_bytes(b'{"eval":"P99","observed":{"ms":76.25,"lost":0}}')
        self.receipt = self.project / "receipt.json"
        self.value = dict(fixture_receipt(), packet="CORE-1", requirement="eval:P99")
        self.pin()

    def pin(self):
        spec = identity(self.spec.read_bytes())
        self.value["sources"] = [{"path": "criteria.md", "before": spec, "after": spec, "error": None}]
        data = self.log.read_bytes()
        self.value["log"].update(bytes=len(data), total_bytes=len(data), sha256=identity(data)["sha256"])
        self.save()

    def save(self):
        self.receipt.write_text(json.dumps(self.value), encoding="utf-8")

    def observe(self):
        before = tree_fingerprint(self.project)
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected command")):
            page = receipts.list_verification_receipts(self.project)
            self.assertNotIn("evaluation", page)
            selected = receipts.inspect_verification_receipt(self.project, path="receipt.json", revision=page["revision"])
        self.assertEqual(before, tree_fingerprint(self.project))
        return selected["observation"]

    def test_one_selection_uses_observed_bytes_no_new_sources_or_legacy_fields(self):
        with patch.object(receipts, "_read", wraps=receipts._read) as read:
            observation = self.observe()
        comparisons = [call.args[1] for call in read.call_args_list]
        self.assertEqual(comparisons.count("criteria.md"), 1)
        self.assertEqual(comparisons.count("receipt.json.log"), 1)
        self.assertEqual(observation["receipt"], self.value)
        result = observation["evaluation"]
        self.assertEqual((result["status"], result["spec"], result["line"]), ("target_met", "criteria.md", 2))
        self.assertEqual(result["metrics"][0]["observed"], "76.25")
        self.assertIsNone(result["metrics"][0]["baseline"])
        self.assertNotIn("evaluation", receipts.load_verification_receipts(self.project)["receipts"][0])
        self.value["requirement"] = "P99"
        self.save()
        self.assertNotIn("evaluation", self.observe())

    def test_guard_beats_improved_goal_and_old_receipt_is_not_a_new_approval(self):
        self.log.write_bytes(b'{"eval":"P99","baseline":{"ms":120,"lost":0},"observed":{"ms":75,"lost":1}}')
        self.pin()
        self.assertEqual(self.observe()["evaluation"]["status"], "guard_failed")
        self.spec.write_bytes(self.spec.read_bytes().replace(b"lost = 0", b"lost <= 1"))
        observation = self.observe()
        self.assertEqual(observation["receipt"]["outcome"], "passed")
        self.assertEqual(observation["evaluation"], {"status": "unverified", "reason": "sources"})
        self.state.write_bytes(self.state.read_bytes().replace(b"criteria.md", b"next.md"))
        with patch.object(receipts, "_read", wraps=receipts._read) as read:
            self.assertEqual(self.observe()["evaluation"]["reason"], "spec")
        self.assertNotIn("next.md", [call.args[1] for call in read.call_args_list])

    def test_untrusted_output_and_stale_plan_suppress_comparison(self):
        self.log.write_bytes(b'{"eval":"P99","observed":{"ms":9,"ms":10,"lost":0}}')
        self.pin()
        self.assertEqual(self.observe()["evaluation"]["reason"], "measurement")
        self.log.write_bytes(b"private text")
        observation = self.observe()
        self.assertEqual(observation["evaluation"]["reason"], "log")
        self.assertNotIn("private text", json.dumps(observation))
        self.state.write_bytes(self.state.read_bytes().replace(b"validation_for: CORE-1", b"validation_for: PRIOR"))
        self.assertEqual(self.observe()["evaluation"]["reason"], "plan")
        self.value["packet"] = "PRIOR"
        self.save()
        self.assertEqual(self.observe()["evaluation"]["reason"], "packet")

    def test_ambiguous_state_cannot_select_the_last_matching_declaration(self):
        original = self.state.read_bytes()
        for field, conflict in ((b"active_spec:", b"active_spec: old.md"),
                                (b"validation_for:", b"validation_for: PRIOR"),
                                (b"  id:", b"  id: PRIOR"),
                                (b"routed_docs:", b"routed_docs: []")):
            with self.subTest(field=field), patch.object(receipts, "_inspect_receipt",
                                                        side_effect=AssertionError("no reads")):
                self.state.write_bytes(original.replace(field, conflict + b"\n" + field, 1))
                with self.assertRaises(receipts.ReceiptNavigationError):
                    receipts.list_verification_receipts(self.project)

    def test_receipt_replaced_during_observation_has_no_result(self):
        read = receipts._read

        def replace(root, name, limit):
            if name == "criteria.md":
                self.value["id"] = "different"
                self.save()
            return read(root, name, limit)

        page = receipts.list_verification_receipts(self.project)
        with patch.object(receipts, "_read", side_effect=replace):
            result = receipts.inspect_verification_receipt(self.project, path="receipt.json", revision=page["revision"])
        self.assertIsNone(result["observation"]["receipt"])
        self.assertNotIn("evaluation", result["observation"])

    def test_permissive_yaml_never_upgrades_an_invalid_protocol_state(self):
        original = self.state.read_bytes()
        for old, new in ((b"version: 2", b"version: 02"), (b"scale: standard", b"scale: unknown"),
                         (b"scale: standard", b""), (b"status: in_progress", b"status: unknown"),
                         (b"validation_for: CORE-1", b"validation_for: &plan CORE-1")):
            with self.subTest(control=new):
                self.state.write_bytes(original.replace(old, new))
                observation = self.observe()
                self.assertEqual(observation["receipt"]["outcome"], "passed")
                self.assertEqual(observation["evaluation"], {"status": "unverified", "reason": "state"})

    def test_only_selected_measurements_need_the_authenticated_library(self):
        from sdad_inspector.evaluation import _readers

        _readers.cache_clear()
        self.addCleanup(_readers.cache_clear)
        with patch("sdad_inspector.engine.authenticate_release_archive", side_effect=ValueError) as verify:
            receipts.list_verification_receipts(self.project)
            receipts.load_verification_receipts(self.project)
            self.value["requirement"] = "P99"
            self.save()
            self.assertNotIn("evaluation", self.observe())
            verify.assert_not_called()
            self.value["requirement"] = "eval:P99"
            self.save()
            observation = self.observe()
            verify.assert_called_once()
        self.assertEqual(observation["receipt"]["outcome"], "passed")
        self.assertEqual(observation["evaluation"], {"status": "unverified", "reason": "reader"})
