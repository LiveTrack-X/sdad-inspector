#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PROJECT = ROOT / "tests" / "fixture-projects" / "state-v2"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.fixture_integrity import fixture_fingerprint  # noqa: E402
from sdad_inspector.engine import bundled_engine_root
from sdad_inspector.report import generate_static_report  # noqa: E402

class SurfaceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: set[str] = set()
        self.attributes: set[str] = set()

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag.casefold())
        self.attributes.update(name.casefold() for name, _ in attrs)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the static report contract.")
    parser.add_argument(
        "--sdad-checkout",
        type=Path,
        default=bundled_engine_root(),
        help="Override the bundled Doctor with an authenticated checkout.",
    )
    args = parser.parse_args(argv)
    engine = args.sdad_checkout.resolve()
    require(engine.is_dir(), "Authenticated Doctor directory is missing.")
    require(FIXTURE_PROJECT.is_dir(), "Synthetic state-v2 fixture project is missing.")
    with tempfile.TemporaryDirectory(prefix="sdad-inspector-report-") as directory:
        temporary_root = Path(directory)
        project_root = (temporary_root / "project").resolve()
        shutil.copytree(FIXTURE_PROJECT, project_root)
        output = temporary_root / "inspection.html"
        before = fixture_fingerprint(project_root)
        result = generate_static_report(
            project_root,
            engine,
            output,
            redact_paths=True,
            redact_evidence=True,
        )
        document = output.read_text(encoding="utf-8")
        parser = SurfaceParser()
        parser.feed(document)
        require(result["bytes"] == len(document.encode("utf-8")), "Report byte count drifted.")
        require(project_root.as_posix() not in document, "Forward-slash project path leaked.")
        require(str(project_root) not in document, "Project path leaked.")
        require(str(engine) not in document, "Engine path leaked.")
        require("&lt;PROJECT_ROOT&gt;" in document, "Path redaction marker is missing.")
        require("evidence_redacted" in document, "Evidence redaction marker is missing.")
        require(
            not ({"script", "link", "iframe", "object", "embed"} & parser.tags),
            "Report contains an active or external-resource element.",
        )
        require("src" not in parser.attributes and "href" not in parser.attributes, "Report can fetch a resource.")
        require("Content-Security-Policy" in document, "Report CSP is missing.")
        after = fixture_fingerprint(project_root)
        require(before == after, "Static report validation modified the inspected project.")
    print(
        "Static report OK: escaped offline HTML, paths/evidence redacted, "
        "outside-project atomic output, project writes 0."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
