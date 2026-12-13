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
