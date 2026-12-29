#!/usr/bin/env python3
"""Offline, checkout-only conformance of Protocol preview and Inspector reads."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "tests" / "fixtures" / "verification-receipts"
MANIFEST_SHA256 = "852e3277648ee0a93cdb17b6fdd020443b19112450968a98f86455d926ada8d0"
sys.path.insert(0, str(ROOT))

from sdad_inspector.receipts import (ReceiptNavigationError, _no_duplicates, inspect_verification_receipt,
                                     list_verification_receipts, load_verification_receipts, validate_receipt)


def verify_corpus(directory):
    raw = (directory / "manifest.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256, "Receipt corpus manifest pin mismatch")
    manifest = json.loads(raw)
    require(manifest["version"] == 1 and set(manifest["files"]) == {"cases.json", "fixture_helper.py"}, "Unsupported corpus manifest")
    for name, digest in manifest["files"].items():
        require(hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest, "Receipt corpus digest mismatch: " + name)


def load_fixture():
    # Verify executable helper bytes before importing any copied fixture code.
    verify_corpus(CORPUS)
    spec = importlib.util.spec_from_file_location("receipt_corpus_fixture", CORPUS / "fixture_helper.py")
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    return fixture, fixture.load_corpus(CORPUS, MANIFEST_SHA256)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def check_reader(fixture, corpus, case, root, *, already_registered=False):
    value, path = fixture.materialize(root, corpus, case) if not already_registered else (None, case.get("receipt_path", "receipt.json"))
    raw = (root / path).read_bytes()
    try:
        decoded = validate_receipt(json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates))
    except (ValueError, RecursionError):
        require(not case["schema_valid"], "Reader rejected an expected valid schema")
    else:
        require(case["schema_valid"], "Reader accepted an invalid schema")
        value = decoded
    expected = case["reader"]
    state_path = root / "sdad-state.yaml"
    if not already_registered and expected not in {"state_unavailable", "unregistered"}:
        state_path.write_bytes(fixture.register_text(state_path.read_bytes().decode("utf-8"), path).encode("utf-8"))
    before = fixture.fingerprint(root)
    try:
        if expected == "state_unavailable":
            try:
                list_verification_receipts(root)
            except ReceiptNavigationError as exc:
                require(exc.code == "receipt_navigation_unavailable", "Unavailable state lost its error distinction")
            else:
                raise AssertionError("Unbounded/unsupported state was accepted")
            return
        page = list_verification_receipts(root)
        require(page["packet"] == "P1", "Current packet label changed")
        if expected in {"unregistered", "unlisted"}:
            require(path not in page["paths"], "Unsafe/unregistered receipt became eligible")
            try:
                inspect_verification_receipt(root, path=path, revision=page["revision"])
            except ReceiptNavigationError as exc:
                require(exc.code in {"receipt_navigation_invalid", "receipt_navigation_unregistered"}, "Wrong selection rejection")
            else:
                raise AssertionError("Unsafe/unregistered selection was accepted")
            return
        require(path in page["paths"], "Registered receipt is missing from list")
        inspected = inspect_verification_receipt(root, path=path, revision=page["revision"])
        for field in ("validation_for", "validation_relation"):
            require(inspected[field] == page[field], f"Plan changed between list and inspection: {field}")
        observation = inspected["observation"]
        legacy = load_verification_receipts(root)
        require(set(legacy) == {"project_root", "packet", "read_at", "receipts", "truncated"}, "Legacy response keys changed")
        require(legacy["receipts"] == [observation], "Legacy and selected observations disagree")
        if expected == "malformed":
            require(observation["receipt"] is None and observation["error"] and observation["source_match"] == "unknown", "Malformed receipt became a success")
        else:
            require(observation["source_match"] == expected, "Wrong current source comparison")
            require(observation["log_match"] == case.get("log_match", "matched"), "Wrong retained-log comparison")
            require(observation["receipt"] == value, "Outcome, historical packet or capture limits were changed")
        return inspected
    finally:
        require(fixture.fingerprint(root) == before, "Reader changed the inspected fixture")


def receipt_cli(protocol, fixture, root, path, option="--preview-connection"):
    before = fixture.fingerprint(root)
    result = subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(protocol / "scripts" / "sdad_evidence.py"),
                             "--project", str(root), option, path],
                            capture_output=True, text=True, encoding="utf-8", timeout=15, cwd=protocol)
    require(fixture.fingerprint(root) == before, f"Protocol {option} wrote to the inspected fixture")
    return result


def check_review(protocol, fixture, root, path, inspected, *, plan="P1"):
    result = receipt_cli(protocol, fixture, root, path, "--review-receipt")
    require(result.returncode == 0, "Protocol could not review the registered receipt: " + result.stderr[-1000:])
    review = json.loads(result.stdout)
    observation = inspected["observation"]
    receipt = observation["receipt"]
    require(review.get("mode") == "receipt_review" and review.get("version") == 1, "Unexpected review format")
    require(review.get("current_packet") == "P1" and review.get("receipt_packet") == receipt["packet"],
            "Review relabeled a packet")
    require(review.get("packet_relation") == ("current" if receipt["packet"] == "P1" else "historical"),
            "Wrong packet relation")
    require(review.get("validation_for") == inspected["validation_for"] == plan,
            "Review and Inspector must preserve the current plan's packet ID")
    require(review.get("validation_relation") == inspected["validation_relation"]
            == ("matched" if plan == "P1" else "mismatch"), "Wrong active validation plan relation")
    for field in ("source_match", "sources", "log_match"):
        require(review.get(field) == observation[field], f"Review/Inspector mismatch: {field}")
    for field in ("id", "requirement", "scope", "outcome", "exit_code", "ended_at", "source_stability"):
        require(field in review and review[field] == receipt[field], f"Review changed the recorded {field}")
    for field in ("bytes", "total_bytes", "complete", "truncated"):
        require(review.get("log", {}).get(field) == receipt["log"][field], f"Review changed log {field}")


def check_evaluations(protocol, fixture):
    """Exercise the actual recorder with a fixed local program, never a project command."""
    for name in ("evaluation.py", "state_contract.py"):
        relative = Path("scripts/sdad_validator") / name
        source = protocol / relative
        reader = ROOT / "sdad_inspector/bundled_engine" / relative
        require(source.read_bytes() == reader.read_bytes(), f"Protocol/Inspector code drift: {name}")
    program = """import json, sys
original = [1, 2, 3]
new = original[:-1] if sys.argv[1] == "loss" else original
before = json.dumps(original)
after = before if sys.argv[1] == "large" else json.dumps(new, separators=(",", ":"))
def measure(text):
    return {"bytes": len(text.encode()), "lost": len(original) - len(json.loads(text))}
print(json.dumps({"eval": "size", "baseline": measure(before), "observed": measure(after)}))
"""
    cases = (("small", "target_met", 0), ("large", "target_missed", 1), ("loss", "guard_failed", 1),
             ("stale", "sources", 2), ("plan", "plan", 2), ("partial", "log", 2),
             ("history", "criterion", 2), ("state", "state", 2))
    for name, expected, code in cases:
        with tempfile.TemporaryDirectory(prefix="sdad-evaluation-") as tmp:
            root = Path(tmp).resolve()
            path = "run.json"
            state = root / "sdad-state.yaml"
            state.write_text(fixture.register_text(fixture.STATE, path), encoding="utf-8")
            (root / "check.py").write_text(program, encoding="utf-8")
            spec = root / "SPEC.md"
            heading = "## Completion Criteria\n"
            if name == "history":
                heading += "\nHistory\n-------\n"
            spec.write_text(heading + "- [eval:size] Preserve rows | bytes <= 7 | lost = 0\n", encoding="utf-8")
            run = subprocess.run([
                sys.executable, "-I", "-B", str(protocol / "scripts/sdad_evidence.py"), "--project", str(root),
                "--file", "SPEC.md", "--file", "check.py", "--output", path, "--packet", "P1",
                "--requirement", "eval:size", "--scope", "Paired JSON samples",
                "--log-bytes", "20" if name == "partial" else "512", "--", sys.executable, "-I", "-B", "check.py", name,
            ], cwd=protocol, capture_output=True, timeout=20)
            require(run.returncode == 0, f"Measurement fixture failed: {name}")
            if name == "stale":
                spec.write_bytes(spec.read_bytes().replace(b"<= 7", b"<= 6"))
            if name == "plan":
                state.write_bytes(state.read_bytes().replace(b"validation_for: P1", b"validation_for: P2"))
            if name == "state":
                state.write_bytes(state.read_bytes().replace(b"scale: standard", b"scale: invalid"))
            before = fixture.fingerprint(root)
            page = list_verification_receipts(root)
            result = inspect_verification_receipt(root, path=path, revision=page["revision"])["observation"]
            cli = receipt_cli(protocol, fixture, root, path, "--review-evaluation")
            require(cli.returncode == code, f"Unexpected Protocol evaluation exit: {name}")
            if name == "state":
                require(not cli.stdout.strip() and "valid current State v2" in cli.stderr,
                        "Invalid state did not prevent a CLI comparison")
                comparison = {"status": "unverified", "reason": "state"}
            else:
                comparison = json.loads(cli.stdout)["evaluation"]
            require(result.get("evaluation") == comparison, f"Inspector evaluation differs: {name}")
            require(comparison.get("reason", comparison["status"]) == expected and
                    (code != 2 or comparison["status"] == "unverified"), f"Unexpected evaluation: {name}")
            require(result["receipt"]["outcome"] == "passed" and fixture.fingerprint(root) == before,
                    f"Changed run or project: {name}")
    return len(cases)


def run_checks(protocol_checkout=None, *, check_reviews=False, compare_evaluations=False):
    if check_reviews and protocol_checkout is None:
        raise ValueError("--check-reviews requires --protocol-checkout")
    if compare_evaluations and protocol_checkout is None:
        raise ValueError("--check-evaluations requires --protocol-checkout")
    fixture, corpus = load_fixture()
    protocol = None
    if protocol_checkout is not None:
        protocol = Path(protocol_checkout).resolve(strict=True)
        require((protocol / "scripts" / "sdad_evidence.py").is_file(), "Explicit Protocol checkout has no collector")
        authoritative = protocol / "tests" / "fixtures" / "verification-receipts"
        verify_corpus(authoritative)
        for name in ("manifest.json", "cases.json", "fixture_helper.py"):
            require((CORPUS / name).read_bytes() == (authoritative / name).read_bytes(), "Protocol/Inspector corpus copy drift: " + name)
    results = []
    reviews = 0
    mismatched_plan_checked = False
    for case in corpus["cases"]:
        try:
            with tempfile.TemporaryDirectory(prefix="sdad-receipt-conformance-") as directory:
                check_reader(fixture, corpus, case, Path(directory).resolve())
            if protocol is not None:
                with tempfile.TemporaryDirectory(prefix="sdad-preview-reader-") as directory:
                    root = Path(directory).resolve()
                    value, path = fixture.materialize(root, corpus, case)
                    result = receipt_cli(protocol, fixture, root, path)
                    if case["preview"] == "reject":
                        require(result.returncode == 2 and not result.stdout.strip(), "Invalid preview did not reject without proposal")
                    else:
                        require(result.returncode == 0, "Valid preview failed: " + result.stderr[-2000:])
                        preview = json.loads(result.stdout)
                        require(preview["current_packet"] == "P1" and preview["receipt_packet"] == value["packet"], "Preview relabeled a packet")
                        require(preview["receipt_sha256"] == fixture.sha256((root / path).read_bytes()), "Preview receipt identity changed")
                        fixture.apply_preview(root, preview)
                        inspected = check_reader(fixture, corpus, case, root, already_registered=True)
                        if check_reviews:
                            check_review(protocol, fixture, root, path, inspected)
                            reviews += 1
                        again = receipt_cli(protocol, fixture, root, path)
                        require(again.returncode == 0 and json.loads(again.stdout)["registration"] == "already_registered"
                                and json.loads(again.stdout)["suggestion"] is None, "Preview is not idempotent")
                        if check_reviews and case["id"] == "current":
                            # Derive one plan conflict in the temporary copy only.
                            state = root / "sdad-state.yaml"
                            state.write_bytes(state.read_bytes().replace(b"validation_for: P1", b"validation_for: P2"))
                            conflict = check_reader(fixture, corpus, case, root, already_registered=True)
                            require(conflict["revision"] != inspected["revision"], "Plan change did not invalidate revision")
                            require(conflict["observation"] == inspected["observation"], "Plan change rewrote the original run")
                            check_review(protocol, fixture, root, path, conflict, plan="P2")
                            mismatched_plan_checked = True
            results.append({"case": case["id"], "status": "passed"})
        except (AssertionError, ValueError, OSError, ReceiptNavigationError, subprocess.TimeoutExpired) as exc:
            results.append({"case": case["id"], "status": "failed", "reason": str(exc)})
    return {"version": 1, "manifest_sha256": MANIFEST_SHA256, "protocol_preview_executed": protocol is not None,
            "registered_reviews_compared": reviews,
            "evaluations_compared": check_evaluations(protocol, fixture) if compare_evaluations else 0,
            "mismatched_plan_checked": mismatched_plan_checked,
            "cases": results, "passed": sum(item["status"] == "passed" for item in results),
            "failed": sum(item["status"] == "failed" for item in results),
            "limits": ["Synthetic cross-checkout observations, not user productivity or release acceptance.",
                       "No network fetch or application runtime dependency; only the explicit local Protocol checkout is invoked."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol-checkout", type=Path, help="Explicit trusted local Protocol source checkout; never fetched")
    parser.add_argument("--check-reviews", action="store_true", help="Also compare a checkout supporting --review-receipt with Inspector")
    parser.add_argument("--check-evaluations", action="store_true", help="Compare selected measured criteria using a fixed synthetic local program")
    args = parser.parse_args(argv)
    try:
        result = run_checks(args.protocol_checkout, check_reviews=args.check_reviews, compare_evaluations=args.check_evaluations)
    except (AssertionError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1
    print(json.dumps(result, indent=2))
    return int(result["failed"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
