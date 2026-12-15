#!/usr/bin/env python3
"""
NTI-1 Conformance Validator & Code Block Runner
Verifies conformance examples and executes all Python code blocks embedded in Markdown specifications.

Two things this validator must not do, both of which it used to:

* Build the event-hash preimage by joining fields with a delimiter. NTI-1 §3.4
  forbids it, because a field value containing the delimiter makes two different
  events produce one preimage. The preimage is RFC 8785 (JCS) canonical JSON, as
  `conformance/issue-18/preimage_reproducibility.json` specifies.
* Accept a chain on linkage alone. NTI-1 §3.4 requires completeness to be
  anchored, because every valid prefix link-verifies. `conformance/audit_anchor.json`
  carries the expected length and final head, and both are checked.

Canonicalization is delegated to `jcs_strict`, which is a real RFC 8785
implementation rather than `json.dumps(sort_keys=True)`. The difference is the
one that makes a Python emitter and a Node verifier disagree about bytes that
both believe they produced: UTF-16 key order, ECMAScript number formatting,
duplicate keys, and integers beyond 2^53. Documents are parsed with
`jcs_strict.parse_strict`, so a duplicate key is refused at parse time instead
of silently keeping the last one.
"""

import argparse
import glob
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import jcs_strict

ROOT_DIR = Path(__file__).parent.parent

EVENT_FIELDS = (
    "event_id",
    "agent_id",
    "request_hash",
    "decision",
    "reason",
    "timestamp",
    "parent_hash",
)

GENESIS_PARENT = "0" * 64

# An identity is active, or it is not. A value outside this set is not a
# lifecycle state, and accepting it would let "banana" read as active.
REVOCATION_STATUSES = frozenset({"active", "suspended", "revoked", "expired"})


def jcs(value: object) -> str:
    """RFC 8785 canonical JSON under the NTI strict profile.

    Delegates to `jcs_strict` so that this validator, the reference implementations
    and the shared vectors are all the same function. It used to be
    `json.dumps(sort_keys=True, ...)`, which sorts by code point rather than UTF-16
    code unit and formats numbers the Python way.
    """
    return jcs_strict.canonicalize_strict(value)


def load_json(path: Path) -> object:
    """Read a JSON document, refusing duplicate keys rather than keeping the last."""
    return jcs_strict.parse_strict(path.read_text(encoding="utf-8"))


def event_preimage(event: dict) -> str:
    """The canonical text an event hash commits to, over the fields NTI-1 §3.4 names."""
    missing = [field for field in EVENT_FIELDS if field not in event]
    if missing:
        raise ValueError(f"audit event missing required fields: {missing}")
    return jcs({field: event[field] for field in EVENT_FIELDS})


def event_hash(event: dict) -> str:
    return hashlib.sha256(event_preimage(event).encode("utf-8")).hexdigest()


def parse_timestamp(value: str) -> datetime:
    text = value[:-1] + "+00:00" if value.endswith("Z") else value
    stamp = datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        raise ValueError(f"timestamp {value!r} carries no timezone")
    return stamp.astimezone(timezone.utc)


def validate_identity(root: Path) -> None:
    identity = load_json(root / "conformance" / "identity.json")
    required = {"agent_id", "algorithm", "public_key_pem", "revocation_status", "created_at"}
    if not required.issubset(identity.keys()):
        raise ValueError(f"identity.json missing required keys: {required - set(identity.keys())}")
    if identity["algorithm"] != "CRYSTALS-Dilithium5":
        raise ValueError("identity.json must specify CRYSTALS-Dilithium5 algorithm")
    status = identity["revocation_status"]
    if status not in REVOCATION_STATUSES:
        raise ValueError(
            f"identity.json revocation_status {status!r} is not one of "
            f"{sorted(REVOCATION_STATUSES)}"
        )


def validate_policy(root: Path) -> None:
    policy = load_json(root / "conformance" / "capability_policy.json")
    required = {"policy_id", "agent_id", "granted_capabilities"}
    if not required.issubset(policy.keys()):
        raise ValueError(
            f"capability_policy.json missing required keys: {required - set(policy.keys())}"
        )


def validate_audit(root: Path) -> None:
    events = load_json(root / "conformance" / "audit_log.json")
    anchor = load_json(root / "conformance" / "audit_anchor.json")

    if not isinstance(events, list) or not events:
        raise ValueError("audit_log.json must contain a non-empty list of events")

    # Linkage, hashes, uniqueness and order.
    expected_parent = GENESIS_PARENT
    seen_ids: set[str] = set()
    previous_stamp: datetime | None = None
    for idx, event in enumerate(events):
        if event["parent_hash"] != expected_parent:
            raise ValueError(
                f"Audit log chain broken at index {idx}: "
                f"expected parent {expected_parent}, got {event['parent_hash']}"
            )
        calculated = event_hash(event)
        if calculated != event["event_hash"]:
            raise ValueError(
                f"Audit log hash mismatch at index {idx}: expected {calculated}, "
                f"got {event['event_hash']}"
            )
        if event["event_id"] in seen_ids:
            raise ValueError(f"Audit log repeats event_id {event['event_id']!r} at index {idx}")
        seen_ids.add(event["event_id"])
        stamp = parse_timestamp(event["timestamp"])
        if previous_stamp is not None and stamp < previous_stamp:
            raise ValueError(
                f"Audit log goes back in time at index {idx}: {event['timestamp']} "
                f"follows an event at {previous_stamp.isoformat()}"
            )
        previous_stamp = stamp
        expected_parent = event["event_hash"]

    # Completeness. Every valid prefix of a chain link-verifies, so the length and
    # the head are what separate a complete log from a truncated one (T-4.1).
    expected_length = anchor["expected_length"]
    if len(events) != expected_length:
        raise ValueError(
            f"Audit log holds {len(events)} events; the anchor expects {expected_length} "
            "(a shorter chain is a truncated log, a longer one was not anchored)"
        )
    if anchor.get("genesis_parent", GENESIS_PARENT) != events[0]["parent_hash"]:
        raise ValueError(
            f"Audit log does not start at the anchored genesis parent: "
            f"{events[0]['parent_hash']}"
        )
    final_head = events[-1]["event_hash"]
    if final_head != anchor["final_head"]:
        raise ValueError(
            f"Audit log head {final_head} is not the anchored head {anchor['final_head']}"
        )


def validate_conformance_examples(root: Path = ROOT_DIR) -> None:
    """Validate structure, chain integrity and completeness of the conformance examples."""
    print("Checking conformance examples...")
    validate_identity(root)
    validate_policy(root)
    validate_audit(root)
    print("✓ Conformance examples successfully validated.")


def self_test() -> None:
    """Check the preimage rule against the fixture that states it."""
    fixture = load_json(ROOT_DIR / "conformance" / "issue-18" / "preimage_reproducibility.json")
    canonical = event_preimage(fixture["event"])
    if canonical != fixture["jcs_canonical"]:
        raise ValueError(
            "preimage does not match the fixture's canonical form:\n"
            f"  computed: {canonical}\n  fixture:  {fixture['jcs_canonical']}"
        )
    digest = event_hash(fixture["event"])
    if digest != fixture["event_hash_sha256"]:
        raise ValueError(
            f"event hash {digest} does not match the fixture's {fixture['event_hash_sha256']}"
        )
    collision = fixture["delimiter_collision"]
    joined = lambda event: ":".join([event["decision"], event["reason"]])  # noqa: E731
    if joined(collision["a"]) != joined(collision["b"]):
        raise ValueError("fixture no longer demonstrates the delimiter collision it records")
    if jcs(collision["a"]) == jcs(collision["b"]):
        raise ValueError("canonical JSON collides where the fixture says it does not")
    print("✓ Preimage rule matches conformance/issue-18/preimage_reproducibility.json.")
    canonicalization_self_test()


def canonicalization_self_test() -> None:
    """Check the strict canonicalizer against the shared vectors.

    `conformance/jcs_parity.py` runs the same vectors against the Node
    implementation; this check is the Python half, kept here so the ordinary
    validator run cannot pass with a canonicalizer that has drifted.
    """
    vectors = load_json(ROOT_DIR / "conformance" / "jcs-vectors" / "canonicalization-vectors.json")

    for case in vectors["canonicalize"]:
        strict = case.get("profile") != "jcs"
        produced = jcs_strict.canonicalize(jcs_strict.parse_strict(case["input"]), strict=strict)
        if produced != case["expected"]:
            raise ValueError(
                f"canonicalization vector {case['id']}: produced {produced!r}, "
                f"expected {case['expected']!r}"
            )

    for case in vectors["reject"]:
        try:
            jcs_strict.canonicalize_strict(jcs_strict.parse_strict(case["input"]))
        except jcs_strict.CanonicalizationError as err:
            if err.reason != case["reason"]:
                raise ValueError(
                    f"canonicalization vector {case['id']}: refused for {err.reason!r}, "
                    f"vectors say {case['reason']!r}"
                ) from err
        else:
            raise ValueError(f"canonicalization vector {case['id']}: accepted, must be refused")

    print(
        f"✓ Canonicalization: {len(vectors['canonicalize'])} canonical forms and "
        f"{len(vectors['reject'])} refusals match the shared vectors."
    )


IMPORT_RE = re.compile(r"^\s*(?:import|from)\s+([A-Za-z_]\w*)", re.MULTILINE)


def missing_dependency(block: str) -> str | None:
    """The first third-party module a block imports that is not installed.

    A specification checkout does not carry the runtime package, so a block that
    imports it cannot run here. Skipping it is honest only if the reason is said
    out loud and a missing standard-library module still fails: that would be a
    defect in the block, not a missing extra.
    """
    stdlib = getattr(sys, "stdlib_module_names", frozenset())
    for name in IMPORT_RE.findall(block):
        if name in stdlib:
            continue
        try:
            found = importlib.util.find_spec(name)
        except (ImportError, ValueError):
            found = None
        if found is None:
            return name
    return None


def run_code_blocks(root: Path = ROOT_DIR) -> None:
    """Extract and execute all Python code blocks from Markdown files."""
    print("Extracting and executing Python code blocks...")

    md_files = glob.glob(str(root / "**" / "*.md"), recursive=True)
    block_count = 0
    skipped: list[str] = []

    for filepath in md_files:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        blocks = re.findall(r"```python\s*\n(.*?)```", content, re.DOTALL)
        for idx, block in enumerate(blocks, start=1):
            block_count += 1
            relative = Path(filepath).relative_to(root)

            absent = missing_dependency(block)
            if absent is not None:
                skipped.append(f"{relative} block {idx}: requires {absent}")
                print(f"  Skipped Python block {idx} in {relative}: requires {absent}, which is not installed.")
                continue

            print(f"  Executing Python block {idx} in {relative}...")

            global_ns = {}
            try:
                exec(block, global_ns)
            except Exception as e:
                print(f"❌ Error executing block {idx} in {filepath}: {e}", file=sys.stderr)
                raise

    executed = block_count - len(skipped)
    message = f"✓ Executed {executed} Python code blocks with 0 errors."
    if skipped:
        packages = sorted({entry.rsplit("requires ", 1)[1] for entry in skipped})
        message += f" {len(skipped)} skipped for missing optional packages: {', '.join(packages)}."
    print(message)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=str(ROOT_DIR),
        help="repository root holding conformance/ (default: this repository)",
    )
    parser.add_argument(
        "--examples-only",
        action="store_true",
        help="skip the Markdown code blocks, for a fast structural check",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="check the event-hash preimage rule against its fixture and exit",
    )
    args = parser.parse_args()
    root = Path(args.root)

    try:
        if args.self_test:
            self_test()
            return
        validate_conformance_examples(root)
        if not args.examples_only:
            run_code_blocks(root)
        print("\nAll conformance checks passed successfully!")
    except Exception as err:
        print(f"\n❌ Validation failed: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
