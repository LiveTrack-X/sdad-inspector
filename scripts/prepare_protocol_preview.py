"""Prepare a source-only, digest-pinned SDAD runtime without modifying either checkout."""
from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sdad_inspector.engine import (
    PREVIEW_MARKER, EngineInfo, authenticate_release_archive, bundled_engine_root, probe_engine,
)
from sdad_inspector.errors import EngineError, InspectorError


def prepare_preview(protocol: Path, destination: Path) -> EngineInfo:
    source = protocol.resolve(strict=True)
    target = destination.resolve()
    if (target.is_relative_to(source) or target.is_relative_to(ROOT)
            or destination.is_symlink() or target.exists()):
        raise EngineError("Choose a fresh directory outside both checkouts.")
    if not target.parent.is_dir():
        raise EngineError("The preview's parent directory must already exist.")
    # Copy the same file list as the authenticated runtime. No project modules,
    # import caches, release marker or checkout-provided allowlist are carried over.
    runtime = bundled_engine_root()
    authenticate_release_archive(runtime)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix="sdad-pair-") as temp:
        staged = Path(temp) / "runtime"
        staged.mkdir()
        for file in runtime.rglob("*"):
            relative = file.relative_to(runtime)
            if not file.is_file() or (relative.as_posix() != "LICENSE" and file.suffix != ".py"):
                continue
            original = source / relative
            if not original.is_file() or original.resolve(strict=True) != original:
                raise EngineError(f"Missing or linked Protocol source: {relative}")
            output = staged / relative
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(original, output)
        (staged / PREVIEW_MARKER).write_bytes(b"SDAD 3.3.x source preview\n")
        # Inspect the independently pinned digest before executing any candidate code.
        info = probe_engine(staged)
        if info.trust != "pinned-source-preview":
            raise EngineError("Expected a source-only preview.")
        if target.exists() or target.is_symlink():
            raise EngineError("The preview destination is no longer empty.")
        staged.rename(target)
    return probe_engine(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol-checkout", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        engine = prepare_preview(args.protocol_checkout, args.output)
    except (InspectorError, OSError) as exc:
        parser.error(str(exc))
    print(f"Source preview: {engine.checkout}\nRuntime SHA-256: {engine.revision}")
