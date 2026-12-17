#!/usr/bin/env python3
"""Check the published vector files for internal consistency.

    python vectors/validate_vectors.py

This does not run the vectors. It checks the thing that is easy to break and
hard to notice: that a vector file still says what it claims. A case with a
verdict outside the enum, two cases sharing an id, a family the file does not
declare, or an exit-code table that no longer matches the vocabulary are all
silent failures for a consumer that reads the file by key.

Exit 0 when every check passes, 1 otherwise.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLIC = HERE / "public-test-vectors.json"
CANON = HERE / "canonicalization-vectors.json"

REQUIRED_CASE_FIELDS = (
    "id",
    "title",
    "family",
    "spec_ref",
    "given",
    "expected_verdict",
    "expected_state",
    "rationale",
)


def check_public(problems: list[str]) -> None:
    data = json.loads(PUBLIC.read_text(encoding="utf-8"))
    vocabulary = data.get("verdict_vocabulary")
    if not isinstance(vocabulary, dict) or not vocabulary:
        problems.append(f"{PUBLIC.name}: missing verdict_vocabulary")
        vocabulary = {}

    schema = data.get("schema")
    if not isinstance(schema, dict):
        problems.append(f"{PUBLIC.name}: missing top-level schema block documenting expected_verdict")
        schema = {}

    verdict_spec = schema.get("expected_verdict") or {}
    enum = verdict_spec.get("enum") or []
    if not enum:
        problems.append(f"{PUBLIC.name}: schema.expected_verdict.enum is missing")
    exit_codes = verdict_spec.get("exit_codes") or {}
    expected_exit = {"PASS": 0, "DENY": 1, "INCONCLUSIVE": 2}
    if exit_codes != expected_exit:
        problems.append(
            f"{PUBLIC.name}: schema.expected_verdict.exit_codes is {exit_codes!r}, expected {expected_exit!r}"
        )
    alias = verdict_spec.get("alias") or {}
    if alias.get("FAIL") != "DENY":
        problems.append(f"{PUBLIC.name}: schema.expected_verdict.alias must map FAIL to DENY")

    cases = data.get("cases") or []
    if not cases:
        problems.append(f"{PUBLIC.name}: no cases")

    seen: dict[str, int] = {}
    families = set(schema.get("families") or [])
    for index, case in enumerate(cases):
        label = case.get("id") or f"<case {index}>"
        for field in REQUIRED_CASE_FIELDS:
            if field not in case:
                problems.append(f"{PUBLIC.name}: {label} is missing {field}")
        verdict = case.get("expected_verdict")
        if enum and verdict not in enum:
            problems.append(f"{PUBLIC.name}: {label} has verdict {verdict!r}, not in {enum}")
        if verdict not in vocabulary:
            problems.append(f"{PUBLIC.name}: {label} uses verdict {verdict!r}, absent from verdict_vocabulary")
        if families and case.get("family") not in families:
            problems.append(f"{PUBLIC.name}: {label} has undeclared family {case.get('family')!r}")
        cid = case.get("id")
        if cid in seen:
            problems.append(f"{PUBLIC.name}: duplicate id {cid!r}")
        elif cid:
            seen[cid] = index

    counts = Counter(c.get("expected_verdict") for c in cases)
    print(f"ok  {PUBLIC.name}: {len(cases)} cases, " + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))


def check_canonicalization(problems: list[str]) -> None:
    data = json.loads(CANON.read_text(encoding="utf-8"))
    for section, required in (("canonicalize", ("id", "input", "expected")), ("reject", ("id", "input", "reason"))):
        cases = data.get(section)
        if not isinstance(cases, list) or not cases:
            problems.append(f"{CANON.name}: missing or empty {section!r}")
            continue
        seen = set()
        for case in cases:
            for field in required:
                if field not in case:
                    problems.append(f"{CANON.name}: {section} case {case.get('id')!r} is missing {field}")
            if case.get("id") in seen:
                problems.append(f"{CANON.name}: {section} duplicate id {case.get('id')!r}")
            seen.add(case.get("id"))

    frozen = data.get("frozen")
    if not isinstance(frozen, list) or not frozen:
        problems.append(f"{CANON.name}: missing or empty 'frozen'")
    else:
        for case in frozen:
            if case.get("kind") not in ("timestamp", "digest", "decimal"):
                problems.append(f"{CANON.name}: frozen case {case.get('id')!r} has unknown kind")
            if not isinstance(case.get("ok"), bool):
                problems.append(f"{CANON.name}: frozen case {case.get('id')!r} needs a boolean 'ok'")

    print(
        f"ok  {CANON.name}: {len(data.get('canonicalize', []))} canonical forms, "
        f"{len(data.get('reject', []))} refusals, {len(data.get('frozen', []))} frozen fields"
    )


def main() -> int:
    problems: list[str] = []
    check_public(problems)
    check_canonicalization(problems)
    if problems:
        print("\nvector validation failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("\nvector files are internally consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
