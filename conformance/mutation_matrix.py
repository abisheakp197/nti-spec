#!/usr/bin/env python3
"""Mutation matrix for conformance/validate.py.

Each case copies the conformance examples, applies one change, and runs the
validator. The expectation is what NTI-1 requires, not what the validator
happened to do: a case that should fail and passes is a defect in the validator.

The cases follow the matrix reported by Xinghua Zhao against the examples
(identity value, re-hashing, truncation, reordering, extra events), plus the
control and the trust-root limit.

    python3 conformance/mutation_matrix.py

Exit status is 0 only when every case matches its expectation.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import validate as v  # noqa: E402


def rehash(events: list[dict]) -> list[dict]:
    """Recompute every parent_hash and event_hash, as a forger with the formula would."""
    parent = v.GENESIS_PARENT
    for event in events:
        event["parent_hash"] = parent
        event["event_hash"] = v.event_hash(event)
        parent = event["event_hash"]
    return events


def load(root: Path, name: str) -> dict:
    return json.loads((root / "conformance" / name).read_text(encoding="utf-8"))


def save(root: Path, name: str, value: object) -> None:
    (root / "conformance" / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


# --- mutations -----------------------------------------------------------------


def control(root: Path) -> None:
    pass


def identity_missing_status(root: Path) -> None:
    identity = load(root, "identity.json")
    del identity["revocation_status"]
    save(root, "identity.json", identity)


def identity_algorithm_ed25519(root: Path) -> None:
    identity = load(root, "identity.json")
    identity["algorithm"] = "Ed25519"
    save(root, "identity.json", identity)


def identity_status_value(root: Path) -> None:
    identity = load(root, "identity.json")
    identity["revocation_status"] = "banana"
    save(root, "identity.json", identity)


def policy_missing_grants(root: Path) -> None:
    policy = load(root, "capability_policy.json")
    del policy["granted_capabilities"]
    save(root, "capability_policy.json", policy)


def audit_reason_edited(root: Path) -> None:
    events = load(root, "audit_log.json")
    events[0]["reason"] = "Action permitted by the operator, honestly"
    save(root, "audit_log.json", events)


def audit_duplicate_event(root: Path) -> None:
    events = load(root, "audit_log.json")
    events.insert(1, dict(events[0]))
    save(root, "audit_log.json", events)


def audit_reordered(root: Path) -> None:
    events = load(root, "audit_log.json")
    events[0], events[1] = events[1], events[0]
    save(root, "audit_log.json", events)


def audit_edited_and_rehashed(root: Path) -> None:
    """Same length, every hash recomputed: the chain is self-consistent but wrong."""
    events = load(root, "audit_log.json")
    events[0]["reason"] = "Action permitted by the operator, honestly"
    save(root, "audit_log.json", rehash(events))


def audit_drop_last(root: Path) -> None:
    events = load(root, "audit_log.json")
    save(root, "audit_log.json", events[:-1])


def audit_drop_last_rehashed(root: Path) -> None:
    events = load(root, "audit_log.json")
    save(root, "audit_log.json", rehash(events[:-1]))


def audit_reordered_rehashed(root: Path) -> None:
    events = load(root, "audit_log.json")
    events[0], events[1] = events[1], events[0]
    save(root, "audit_log.json", rehash(events))


def audit_drop_first(root: Path) -> None:
    events = load(root, "audit_log.json")
    save(root, "audit_log.json", events[1:])


def audit_append_event(root: Path) -> None:
    events = load(root, "audit_log.json")
    extra = dict(events[-1])
    extra["event_id"] = "evt-00000000-0000-0000-0000-000000000003"
    extra["timestamp"] = "2026-02-01T12:10:00Z"
    events.append(extra)
    save(root, "audit_log.json", rehash(events))


def audit_empty(root: Path) -> None:
    save(root, "audit_log.json", [])


def audit_timestamp_reversed(root: Path) -> None:
    events = load(root, "audit_log.json")
    events[0]["timestamp"] = "2026-02-01T13:00:00Z"
    save(root, "audit_log.json", rehash(events))


def audit_and_anchor_rehashed(root: Path) -> None:
    """The forger also rewrites the anchor. Nothing in the repository can catch this."""
    events = load(root, "audit_log.json")
    events[0]["reason"] = "Action permitted by the operator, honestly"
    events = rehash(events)
    save(root, "audit_log.json", events)
    anchor = load(root, "audit_anchor.json")
    anchor["expected_length"] = len(events)
    anchor["final_head"] = events[-1]["event_hash"]
    save(root, "audit_anchor.json", anchor)


CASES: list[tuple[str, str, Callable[[Path], None], int]] = [
    ("control", "unmutated examples", control, 0),
    ("identity-missing-status", "identity.json without revocation_status", identity_missing_status, 1),
    ("identity-algorithm", "algorithm changed to Ed25519", identity_algorithm_ed25519, 1),
    ("identity-status-value", "revocation_status set to \"banana\"", identity_status_value, 1),
    ("policy-missing-grants", "capability_policy.json without granted_capabilities", policy_missing_grants, 1),
    ("audit-reason", "an event's reason changed, hashes untouched", audit_reason_edited, 1),
    ("audit-duplicate", "an event duplicated", audit_duplicate_event, 1),
    ("audit-reorder", "two events swapped, hashes untouched", audit_reordered, 1),
    ("audit-rehash", "an event edited and the whole chain re-hashed", audit_edited_and_rehashed, 1),
    ("audit-truncate", "the last event removed, remaining chain untouched", audit_drop_last, 1),
    ("audit-truncate-rehash", "the last event removed and the chain re-hashed", audit_drop_last_rehashed, 1),
    ("audit-reorder-rehash", "two events swapped and the chain re-hashed", audit_reordered_rehashed, 1),
    ("audit-drop-first", "the first event removed", audit_drop_first, 1),
    ("audit-append", "an extra event appended and the chain re-hashed", audit_append_event, 1),
    ("audit-empty", "no events at all", audit_empty, 1),
    ("audit-time", "an event moved later in time, chain re-hashed", audit_timestamp_reversed, 1),
    ("trust-root", "tampered chain with the anchor rewritten to match", audit_and_anchor_rehashed, 0),
]


def run_case(mutate: Callable[[Path], None]) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(
            HERE,
            root / "conformance",
            ignore=shutil.ignore_patterns("mutation_matrix.py", "__pycache__"),
        )
        mutate(root)
        process = subprocess.run(
            [sys.executable, str(HERE / "validate.py"), "--root", str(root), "--examples-only"],
            capture_output=True,
            text=True,
        )
        last = [line for line in process.stderr.strip().splitlines() if line.strip()]
        return process.returncode, (last[-1] if last else "")


def main() -> int:
    failures = 0
    print(f"{'case':24} {'expected':9} {'observed':9} verdict  detail")
    for name, description, mutate, expected in CASES:
        code, detail = run_case(mutate)
        matched = (code != 0) == (expected != 0)
        failures += 0 if matched else 1
        print(
            f"{name:24} {'fail' if expected else 'pass':9} "
            f"{'fail' if code else 'pass':9} {'OK' if matched else 'MISMATCH':8} "
            f"{description}"
        )
        if not matched:
            print(f"    {detail[:300]}")

    caught = sum(1 for _, _, _, expected in CASES if expected == 1)
    print(f"\n{caught} of {len(CASES)} cases must fail; {failures} mismatch(es).")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
