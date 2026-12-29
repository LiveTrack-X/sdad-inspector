"""Pure comparison for an opt-in, selected v1 receipt. No I/O or execution."""
from __future__ import annotations

from decimal import Decimal
import json
import operator
import re

_ID = re.compile(r"eval:([A-Za-z0-9][A-Za-z0-9._-]{0,63})")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_RAW_BLOCK = re.compile(r"^ {0,3}<(pre|script|style|textarea)(?=[ \t>]|$)", re.IGNORECASE)
_SETEXT = re.compile(r"^ {0,3}(?:=+|-+)[ \t]*$")
_NUMBER = r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,9})?"
_CONDITION = re.compile(rf"([A-Za-z][A-Za-z0-9_.-]{{0,47}}) (<=|>=|=) ({_NUMBER})")
_COMPARE = {"<=": operator.le, ">=": operator.ge, "=": operator.eq}


def _criteria(text: str, requirement: str):
    """Recognize only column-zero rows under the exact level-two heading."""
    prefix = f"- [{requirement}]"
    active = comment = paragraph = False
    fence = raw_end = ""
    for number, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        previous_paragraph, paragraph = paragraph, False
        if raw_end:
            if raw_end in line.lower():
                raw_end = ""
            continue
        marker = _FENCE.match(line)
        if fence:
            if (marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence)
                    and not marker[2].strip(" \t")):
                fence = ""
            continue
        if not comment and marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
            continue
        if not comment and (block := _RAW_BLOCK.match(line)):
            closing = f"</{block[1].lower()}>"
            if closing not in line.lower():
                raw_end = closing
            continue
        # Even a peer heading with a trailing comment ends the previous section.
        if not comment and re.match(r"^ {0,3}#{1,2}(?:[ \t]|$)", line):
            active = line.rstrip(" \t") == "## Completion Criteria"
        if comment or "<!--" in line:
            for token in re.findall(r"<!--|-->", line):
                comment = token == "<!--"
            continue
        # Underlined peer headings end this section too. A horizontal rule
        # after a blank line is only a divider.
        if previous_paragraph and _SETEXT.fullmatch(line):
            active = False
            continue
        paragraph = bool(line.strip()) and not re.match(r"^ {0,3}(?:#|>|[-+*] |\d+[.)] )", line)
        if active and line.startswith(prefix):
            yield number, line[len(prefix):]


def _criterion(data: bytes, requirement: str):
    if len(data) > 64 * 1024:
        raise ValueError
    (line, tail), = _criteria(data.decode("utf-8-sig"), requirement)
    principle, *tests = tail.strip().split("|")
    principle = principle.strip()
    if (not tail.startswith(" ") or not 1 <= len(principle) <= 240
            or not principle.isprintable() or not 1 <= len(tests) <= 5):
        raise ValueError
    conditions = {}
    for test in tests:
        match = _CONDITION.fullmatch(test.strip())
        if not match or match[1] in conditions:
            raise ValueError
        conditions[match[1]] = (match[2], match[3])
    return line, principle, conditions


def _unique(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError
    return fields


def _decimal(value: str) -> Decimal:
    if not re.fullmatch(_NUMBER, value):
        raise ValueError
    return Decimal(value)


def _measurements(data: bytes, label: str, conditions: dict):
    if len(data) > 4096:
        raise ValueError
    sample = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                        parse_int=_decimal, parse_float=_decimal, parse_constant=_decimal)
    if (not isinstance(sample, dict) or sample.keys() - {"eval", "baseline", "observed"}
            or sample.get("eval") != label or "observed" not in sample):
        raise ValueError
    for key in sample.keys() - {"eval"}:
        values = sample[key]
        if (not isinstance(values, dict) or values.keys() != conditions.keys()
                or not all(isinstance(v, Decimal) for v in values.values())):
            raise ValueError
    return sample


def evaluate(*, receipt: dict, packet: str, validation_relation: str, active_spec: str | None,
             spec: bytes | None, source_match: str, log_match: str, retained: bytes | None) -> dict:
    """Compare thresholds only. Inputs must come from the same bounded review."""
    def unknown(reason):
        return {"status": "unverified", "reason": reason}

    requirement = receipt["requirement"]
    label = _ID.fullmatch(requirement)
    if not label:
        return unknown("criterion")
    if receipt["packet"] != packet:
        return unknown("packet")
    if validation_relation != "matched":
        return unknown("plan")
    if receipt["outcome"] != "passed" or receipt["exit_code"] != 0:
        return unknown("run")
    if not active_spec or active_spec not in {s["path"] for s in receipt["sources"]}:
        return unknown("spec")
    if spec is None or receipt["source_stability"] != "stable" or source_match != "matched":
        return unknown("sources")
    try:
        line, principle, conditions = _criterion(spec, requirement)
    except ValueError:
        return unknown("criterion")
    log = receipt["log"]
    if not retained or log_match != "matched" or not log["complete"] or log["truncated"]:
        return unknown("log")
    try:
        sample = _measurements(retained, label[1], conditions)
    except (ValueError, RecursionError):
        return unknown("measurement")
    metrics = []
    for name, (op, target) in conditions.items():
        observed = sample["observed"][name]
        baseline = sample["baseline"][name] if "baseline" in sample else None
        metrics.append({"name": name, "op": op, "target": target,
                        "baseline": format(baseline, "f") if baseline is not None else None,
                        "observed": format(observed, "f"), "met": _COMPARE[op](observed, Decimal(target))})
    status = "target_met" if metrics[0]["met"] else "target_missed"
    if any(not m["met"] for m in metrics[1:]):
        status = "guard_failed"
    return {"status": status, "spec": active_spec, "line": line, "principle": principle, "metrics": metrics}
