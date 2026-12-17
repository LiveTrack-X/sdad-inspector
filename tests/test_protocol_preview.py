from __future__ import annotations

import shutil
import sys
from unittest.mock import patch

from sdad_inspector.engine import (
    PREVIEW_MARKER, _release_tree_digest, authenticate_release_archive,
    bundled_engine_root, probe_engine, run_doctor,
)
from sdad_inspector.errors import EngineError, PackageError
from sdad_inspector.packaging import stage_release_engine
from sdad_inspector.snapshot import inspect_project
from test_core import WorkspaceCase, tree_fingerprint


class SourcePreviewTests(WorkspaceCase):
    def setUp(self):
        super().setUp()
        self.preview = self.root / "source-preview"
        shutil.copytree(bundled_engine_root(), self.preview, ignore=shutil.ignore_patterns(
            ".sdad-release.json", "__pycache__", "*.pyc"))
        (self.preview / PREVIEW_MARKER).write_bytes(b"SDAD 3.3.x source preview\n")
        self.digest = _release_tree_digest(self.preview)

    def test_unrecognized_tree_never_executes(self):
        (self.preview / PREVIEW_MARKER).write_bytes(b"unrecognized preview\n")
        with patch("sdad_inspector.engine._run") as child:
            with self.assertRaisesRegex(EngineError, "pinned content"):
                probe_engine(self.preview)
            child.assert_not_called()

    def test_labeled_source_only_identity_and_rescan_guard(self):
        with patch("sdad_inspector.engine.PREVIEW_TREE_SHA256", self.digest):
            before = tree_fingerprint(self.project)
            engine = probe_engine(self.preview)
            snapshot = inspect_project(self.project, self.preview)
            self.assertIn("preview", snapshot["protocol"]["engine_display_name"])
            self.assertIsNone(snapshot["engine"]["release_tag"])
            self.assertFalse(snapshot["engine"]["clean"])
            self.assertEqual(snapshot["engine"]["revision"], self.digest)
            self.assertEqual(tree_fingerprint(self.project), before)
            with self.assertRaises(EngineError):
                authenticate_release_archive(self.preview)
            with self.assertRaises(PackageError):
                stage_release_engine(self.preview, self.root / "released")
            self.assertFalse((self.root / "released").exists())
            with patch.object(sys, "frozen", True, create=True), self.assertRaises(EngineError):
                probe_engine(self.preview)
            (self.preview / "scripts/sdad.py").write_text("invalid", encoding="utf-8")
            with patch("sdad_inspector.engine._run") as child:
                with self.assertRaises(EngineError):
                    run_doctor(engine, self.project)
                child.assert_not_called()

    def test_reject_mixed_release_marker_and_ignored_import_artifacts(self):
        with patch("sdad_inspector.engine.PREVIEW_TREE_SHA256", self.digest):
            for file in (".sdad-release.json", "scripts/extra.pyc", "scripts/__pycache__/untracked.pyc"):
                with self.subTest(file=file):
                    path = self.preview / file
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(b"{}")
                    with patch("sdad_inspector.engine._run") as child:
                        with self.assertRaises(EngineError):
                            probe_engine(self.preview)
                        child.assert_not_called()
                    path.unlink()
