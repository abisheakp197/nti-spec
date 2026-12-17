# NTI-1 Conformance Test Suite & Examples

This directory contains official NTI-1 conformance JSON examples and the python validation engine.

## Contents

- `identity.json` — Conformance example for Pillar 1 (Identity), defining a CRYSTALS-Dilithium5 key specification.
- `capability_policy.json` — Conformance example for Pillar 2 (Governance), defining capabilities and caveats.
- `audit_log.json` — Conformance example for Pillar 4 (Audit), defining a SHA-256 hash-chained event trail.
- `audit_anchor.json` — The completeness anchor for that trail: expected length, genesis parent and final head.
- `validate.py` — Automated validator that checks the examples, the completeness anchor, and executes Python code blocks across the specification.
- `mutation_matrix.py` — Seventeen changes to the examples, each run against the validator, with the outcome NTI-1 requires.
- `jcs_strict.py` — Strict RFC 8785 canonicalizer for signed payloads: UTF-16 key order, ECMAScript number formatting, duplicate-key refusal, safe-integer rule, frozen timestamp/digest/decimal fields.
- `jcs-vectors/canonicalization-vectors.json` — The shared test set both implementations are checked against.
- `jcs-vectors/canonicalize.mjs` — Reference implementation of the same profile in ECMAScript.
- `jcs_parity.py` — Runs the vectors through both implementations and fails on any difference.

## What the validator checks, and what it does not

NTI-1 §3.4 makes the event hash SHA-256 over RFC 8785 (JCS) canonical JSON of
the seven named fields, and requires completeness to be anchored. Both were
missing here until a mutation matrix found them; both are checked now.

| Change to the examples | Result |
| --- | --- |
| an event edited, hashes left alone | refused (hash mismatch) |
| an event edited and the chain re-hashed | refused (head differs from the anchor) |
| the last event removed | refused (length differs from the anchor) |
| the last event removed and the chain re-hashed | refused (length) |
| events reordered, with or without re-hashing | refused (linkage, or head and timestamps) |
| an extra event appended and re-hashed | refused (length) |
| an event duplicated | refused (linkage, or repeated `event_id`) |
| a timestamp moved backwards, chain re-hashed | refused (order) |
| `revocation_status` set to a value outside the lifecycle | refused (enum) |
| a field containing `:` chosen to collide under delimiter joining | refused (the preimage is canonical JSON, not a join) |
| tampering with the chain **and** the anchor rewritten to match | **accepted** |

The last row is not a defect in the validator: the anchor is the trust root. A
log is only as complete as the length and head somebody else holds, which is why
§3.4 says completeness is anchored to a published root or an externally
witnessed head. In this example the anchor is pinned in the repository so the
check is reproducible; a deployment publishes or witnesses it elsewhere.

Signatures are not checked here. The examples are JSON structure, and the
signature over an event is the runtime's work (`ube-foundation`); the validator's
job is to show the shape a conforming record has and that a chain cannot be
quietly edited, truncated or reordered.

## Canonicalization

A signature is over bytes, and two implementations that serialize the same
document differently produce two signatures that each verify only on their own
side. `json.dumps(sort_keys=True)` and `JSON.stringify` disagree in five ways
that matter here:

| Difference | Python | ECMAScript | Rule |
| --- | --- | --- | --- |
| Key order | code point | UTF-16 code unit | UTF-16 code unit |
| `1.0` | `1.0` | `1` | `1` |
| `1e-7` | `1e-07` | `1e-7` | `1e-7` |
| Duplicate keys | last wins | last wins | refused at parse time |
| `9007199254740993` | exact | `9007199254740992` | refused above 2^53-1 |

`jcs_strict.py` is the Python implementation, `jcs-vectors/canonicalize.mjs` is
the ECMAScript one, and both are checked against the same expected strings:

```python
import jcs_strict

assert jcs_strict.canonicalize_strict({"b": 1, "a": [True, None]}) == '{"a":[true,null],"b":1}'
assert jcs_strict.canonicalize(1e-7) == "1e-7"
assert jcs_strict.canonicalize(1.0) == "1"

try:
    jcs_strict.canonicalize_strict(jcs_strict.parse_strict('{"a":1,"a":2}'))
except jcs_strict.CanonicalizationError as err:
    assert err.reason == "duplicate-key", err.reason
else:
    raise AssertionError("duplicate keys must be refused at parse time")

try:
    jcs_strict.canonicalize_strict(jcs_strict.parse_strict("9007199254740993"))
except jcs_strict.CanonicalizationError as err:
    assert err.reason == "unsafe-integer", err.reason
else:
    raise AssertionError("integers above 2^53-1 must be refused")

jcs_strict.check_timestamp("2026-12-07T09:00:00Z", "recorded_at")
jcs_strict.check_digest("sha256:" + "0" * 64, "merkle_root")
jcs_strict.check_decimal("2500.50", "max_amount_per_action")
print("strict canonicalization rules hold")
```

The full set, including the cases that must be refused, is in
`jcs-vectors/canonicalization-vectors.json`. `jcs_parity.py` runs it through
both implementations and compares them case by case; a missing Node runtime is
reported as a skip, not as a pass.

## Execution

To validate all conformance examples and run embedded code blocks:

```bash
python3 conformance/validate.py                 # examples, anchor and every Python code block
python3 conformance/validate.py --examples-only # the examples only, without the Markdown
python3 conformance/validate.py --self-test     # the preimage rule against its fixture
python3 conformance/mutation_matrix.py          # seventeen mutations, and what must happen to each
```
