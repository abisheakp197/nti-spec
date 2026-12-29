# AMEP ↔ NTI mapping: three divergences

Status: draft for comment. Written from the artifacts in this repository and in
`Neutral-Trust-Infrastructure/interop/amep/`, not from recollection. The AMEP
column records what we understand from the mapping conversation; it needs
correction from the AMEP side before anyone treats it as agreed.

## Read this first: two names for one object

The observation object is called `observed_status` in `nti.receipt.pq/4` and
`receiver_observation` in the WIMSE interop schema. Same content, same role,
two names. Any mapping that does not say which name it means will silently
compare different things.

| Where | Name |
| --- | --- |
| `nti.receipt.pq/4` receipts | `observed_status` |
| `conformance/schema/nti-receipt-schema.json` (WIMSE fork) | `receiver_observation` |
| `conformance/schema/nti-receipt-schema-v2.json` (WIMSE fork) | `receiver_observation`, five Merkle slots |

## 1. `unknown` vs `never-attempted`: NTI signs the intent state difference

Three refusals that look identical from the outside are kept apart inside the
signature:

| Receipt | `reported_mode` | `reason_code` | `source_id` | `response_digest` | `decision` |
| --- | --- | --- | --- | --- | --- |
| `receipt-never-attempted.json` | `not_attempted` | `not_attempted` | `null` | `null` | `Deny` |
| `receipt-unknown.json` | `none` | `unknown` | `null` | `null` | `Deny` |
| `receipt-revoked.json` | `policy_constant` | `revoked` | `policy:nti-interop` | set | `Deny` |

Every other field that could distinguish them is null, and all three carry the
same `decision`. The signed `(reported_mode, reason_code)` pair is the only
thing that separates "we never asked", "we asked and learned nothing" and "we
asked and the authority said revoked".

That distinction is operational:

- `not_attempted` is a gap in our own process.
- `unknown` is a gap in the registry's answer.
- `revoked` is a decision taken by the issuing authority.

AMEP's effect receipt records an effect. If it has no equivalent mode/reason
pair, then a NTI `never-attempted` mapped onto an AMEP receipt is
indistinguishable from a refused-but-checked step, and an auditor cannot tell
an operational gap from a policy decision.

Open: does the AMEP effect receipt carry a check-mode field, or only the
outcome? If only the outcome, the mapping loses a distinction NTI treats as
security-relevant.

## 2. `same-operator`: NTI proves downstream execution from the receiver's observation

`receipt-same-operator.json` is a sound step, allowed, signed by a sidecar
running under the same operator as the agent:

```json
"actor":     "agent:browser-01@org:example-lab",
"signer_id": "org:example-lab",
"observed_status": {"reported_mode": "policy_constant", "reason_code": "active",
                    "source_id": "policy:nti-interop", "response_digest": "<sha256>"}
```

`action.signer_id` is inside the signature, and the actor URI names its
operator, so `same_operator` is decidable from the receipt alone:

```console
$ nti-conformance --receipt receipt-same-operator.json --public-key receipt-same-operator.pub
PASS: nti.receipt.pq/4 decision=Allow
  signer org:example-lab (same operator as actor)
```

The divergence is who establishes that the step executed. In AMEP that is the
effect receipt, emitted by the receiver. In NTI the signer emits the receipt and
carries the receiver's observation — `response_digest` over the canonical
response, `source_id` naming the vantage point. The receiver does not
countersign.

That is weaker than a countersigned effect receipt and stronger than an
unsigned claim: the signer cannot alter the observation after signing, because
`observed_status` is one of the four leaves of the Merkle root, but the signer
still chooses which observation to record.

Open: when an AMEP effect receipt and a NTI `observed_status` describe the same
step and disagree, which one is evidence? Today nothing arbitrates, and both
are signed.

## 3. Revocation time: `revoked_at` separates check time from effective time

`revoked_at` is present in the `/4` receipt format (`V4_STATUS_KEYS`) and is
null in every case except `receipt-revoked.json`:

```json
"recorded_at": "2026-12-07T09:00:00Z",
"revoked_at":  "2026-12-07T08:55:00Z"
```

Without `revoked_at`, a receipt records only when we looked. With it, the
receipt records when the revocation took effect, and the two are different
facts: a decision taken at 08:57 was taken against a chain that had already
been revoked at 08:55, even though no check had observed it. Retroactive
adjudication needs both timestamps, because the check time alone makes an
already-revoked step look sound.

Current state of the normative text: `NTI-1.md` contains no occurrence of
`revoked_at`, `observed_status`, `response_digest` or `reported_mode`. The
receipt vocabulary today is defined in `interop/amep/`, not in the
specification. Adding `revoked_at` to the spec is the change that closes that
gap, and it should be added together with `recorded_at`, since neither means
much alone.

Open: does AMEP order effects by the time it checked or by the time the
revocation took effect? If it is check time, the two models disagree on which
step was the first sound one after a revocation.

## 4. Revision 2: status evidence and authority binding

Review comment on this mapping asked for three things: bind the digest of the
status response with its source, version and read time; bind the capability
token reference and the signing key identifier inside the signed body; and report
the integrity verdict and the authority verdict apart so a reader can see which
layer refused. `nti.wimse.interop/2` is the answer to all three.

### What is inside the signed body

| Field | Where | Committed by |
| --- | --- | --- |
| `response_digest` | `receiver_observation` | Merkle slot 3 |
| `source_id` | `receiver_observation` | Merkle slot 3 |
| `source_version` | `receiver_observation` | Merkle slot 3 |
| `recorded_at` | `receiver_observation` | Merkle slot 3 |
| `revoked_at` | `receiver_observation` | Merkle slot 3, present and nullable |
| `capability_token_ref` | `action` | Merkle slot 1 |
| `signing_key_id` | top level | Merkle slot 5 |

The root is five slots:

```text
1  action
2  {"decision": ...}
3  receiver_observation
4  {"receipt_id": ..., "issued_at": ...}
5  {"signing_key_id": ...}
```

Slot 5 is new and is the reason the revision number moves. Revision 1 carried no
key identifier at all. A verifier that selects a key by name is only safe if the
name is inside the root: otherwise the name can be re-pointed at another key
after signing and every other check still passes. `signing_key_id` is
`sha256:` + the SHA-256 of the ML-DSA-87 public key bytes, so a verifier holding
the key can check the name as well as the signature.

`capability_token_ref` was already inside `action` in revision 1, so it was
already root-bound. It is listed here because the requirement named it, and
because a swapped token reference now has a test that fails.

### Two layers, three verdicts

| Verdict | Question | Answers |
| --- | --- | --- |
| `integrity_verdict` | Are the bytes intact? | structure, canonicalisation, Merkle root, signature, `signing_key_id` against the supplied key |
| `authority_verdict` | Does the claim stand? | status provenance, freshness, the grant that authorised it, the arrival conclusion |
| `final_verdict` | What should a gate do? | `PASS`, `FAIL` or `INCONCLUSIVE`, with exit code 0, 1 or 2 |

Missing or stale status provenance fails closed as INCONCLUSIVE, never PASS.
A definite integrity failure outranks an unknown, so an edited receipt is FAIL
even if it is also missing a field, and the missing field is still listed.

The overall verdict stays three-valued. A layer that was never put to its
question -- because an earlier layer refused the document, so the status
questions were never asked of these bytes -- reports `NOT EVALUATED`, which is a
*layer* state and never a fourth overall word. Combining the layers follows one
rule: a definite contradiction is `FAIL`, and a layer that could not answer,
including one that was never reached, is `INCONCLUSIVE`.

An `INCONCLUSIVE` carries a reason code, so a reader can tell the two repairs
apart:

| Code | Meaning | What a receiver does |
| --- | --- | --- |
| `NOT_EVALUABLE` | the evidence needed to ask the question is absent or could not be bound to this receipt | supply it, or hold |
| `STALE` | the evidence was read and does not describe the instant asked about | ask the source again |

A consumer that compares `final_verdict` against `PASS`/`FAIL`/`INCONCLUSIVE`
needs no change; a consumer that logs a single word for every non-pass loses the
distinction between "nothing to read" and "read too long ago".

A layer the receipt does not engage at all reports `NOT APPLICABLE`, not `PASS`:
nothing was skipped, and `PASS` would claim an answer to a question nobody put. It
ranks with `PASS` when layers combine, so the overall verdict is unchanged. Both
of the layer words that are not verdicts — `NOT EVALUATED` and `NOT APPLICABLE` —
are layer state only.

An authority answer also names what it rests on, in `authority_evidence`:
`issuer_account` (the receipt's own root-bound status fields), `status_source` (a
supplied `nti.status-response/1` that verified and bound to the receipt),
`unverified_status_source`, `absent`, or `null` when the layer was not applicable
or never reached. The verdict says whether the answer held; the provenance says
who gave it, and a receiver that needs the status source's own word must ask for
it. See [`docs/revision-2/README.md`](../revision-2/README.md).

A `FAIL` carries a code only when a layer above the refusing one was never
reached, so the report names both the contradiction and the question that was
never put. The verdict still decides the gate: a code never softens a `FAIL`.

### Revision 1 is frozen, not silently invalidated

Revision 1 receipts are published interop artifacts with pinned roots and a
four-slot recipe. Adding a fifth slot changes every root, so revision 1 keeps its
own recipe and is verified under it. The verifier refuses to check a receipt
under a revision it does not name, because the two recipes are not
interchangeable. Revision 1 receipts are reported with a note saying they predate
the provenance requirement.

The open question for the interop profile is whether revision 1 should be
withdrawn once revision 2 is agreed. This document does not answer it.

### Artifacts

| What | Where |
| --- | --- |
| Schema, revision 2 | `conformance/schema/nti-receipt-schema-v2.json` in the WIMSE fork |
| Six signed vectors with expected verdicts | `interop/wimse-v2/` in `Neutral-Trust-Infrastructure` |
| Verifier | `nti-conformance` 0.4.0 |

## Reproducing

From a checkout of `Neutral-Trust-Infrastructure`:

```console
$ python -m venv /tmp/amep && /tmp/amep/bin/pip install dilithium-py
$ PYTHONPATH=packages/nti-conformance/src /tmp/amep/bin/python \
    packages/nti-conformance/src/nti_conformance/cli.py \
    --receipt interop/amep/receipts/receipt-same-operator.json \
    --public-key interop/amep/keys/receipt-same-operator.pub
PASS: nti.receipt.pq/4 decision=Allow
  signer org:example-lab (same operator as actor)
```

Each receipt has its own public key in `interop/amep/keys/`; pairing a receipt
with another case's `.pub` fails the signature check, which is the intended
behaviour.

The receipts in `interop/amep/receipts/` were signed with `ube-foundation`
0.5.0. Earlier 0.4.x cores sign the pre-standardisation Dilithium variant:
valid under their own verifier, rejected by any FIPS 204 implementation.
