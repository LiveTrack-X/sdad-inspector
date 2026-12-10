"""Filesystem comparison for the small, isolated no-write test projects."""
from __future__ import annotations

import hashlib
from pathlib import Path


def fixture_fingerprint(root: Path) -> dict[str, tuple[int, str]]:
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            content = "link:" + str(path.readlink())
        elif path.is_dir():
            content = "directory"
        else:
            content = hashlib.sha256(path.read_bytes()).hexdigest()
        result[path.relative_to(root).as_posix()] = (path.lstat().st_mtime_ns, content)
    # The root timestamp also detects a temporary entry created and removed there.
    result["."] = (root.stat().st_mtime_ns, "directory")
    return result
