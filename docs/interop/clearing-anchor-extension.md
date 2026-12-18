# The neutral clearing anchor: `nti.wimse.interop/3`

Status: draft for comment. This document describes a revision that exists as
running code and pinned vectors; it is not yet an agreed revision of anything.
Written from the artifacts in `Neutral-Trust-Infrastructure/interop/wimse-v3/`,
not from recollection.

## What this revision adds

Revisions 1 and 2 answer two questions about one artifact: are the bytes intact,
and does the claim stand. Neither can answer a third question that a clearing
network has to answer:

> Was this redemption entered into a log that gives one answer, and is it the only
> redemption of this token?

A receipt on its own cannot answer that, because the answer is a fact about
*other* artifacts. Revision 3 adds two layers that consume inputs from outside the
receipt:

| Layer | Question | Inputs |
| --- | --- | --- |
| `anchor_verdict` | Is the redemption in a log this deployment accepts, and did that log give one answer? | the receipt's anchor, an accepted-log policy, the checkpoints seen elsewhere |
| `clearing_verdict` | Is this the only redemption of this token? | the receipt's anchor leaf, the redemptions seen elsewhere |

Both are additive. A receipt with `anchor: null` is still a valid revision 3
receipt, and local deployments can keep issuing offline receipts that make no
anchor claim at all. What changes is that the claim, when made, is now checkable
by a third party who was not present at issuance.

## Neutral interfaces

Four roles. They are described by function and by what a verifier needs from
them, not by who fills them.

| Role | Function | What a verifier needs |
| --- | --- | --- |
| Transparency log | appends redemption records, publishes an append-only head, serves inclusion proofs | `log_id`, checkpoint over `(log_id, tree_size, tree_head, beacon_round)`, inclusion path |
| Clearing registry | assigns a global sequence to each redemption, so two redemptions of one token have an order | `global_sequence` per redemption, observable as a redemption record |
| Status anchor | answers "is this grant still live" with provenance | `source_id`, `source_version`, `response_digest`, `recorded_at` |
| Accepted-log trust store | states which logs, checkpoint keys and status sources a deployment accepts | a policy document with a `policy_id` |

One operator may hold more than one role, and any number of qualified operators
may hold each role. The vectors use two log identifiers (`example-a`,
`example-b`) only because a duplicate-across-logs case needs two; the
specification has no preferred log and no default.

## Field bindings

The `anchor` key is required at the top level of a revision 3 receipt and may be
`null`. It is committed by a sixth Merkle slot, so removing it changes the root:
an anchored receipt cannot be downgraded after signing, and a revision 2 receipt
cannot be relabelled as revision 3.

| Field | Type | Required when `anchor` is not null | Committed by |
| --- | --- | --- | --- |
| `anchor` | object or `null` | always present | slot 6, `{"anchor": ...}` |
| `anchor.log_id` | string | yes | slot 6 |
| `anchor.policy_id` | string | yes | slot 6 |
| `anchor.tree_size` | integer | yes | slot 6 |
| `anchor.tree_head` | hex string, 32 bytes | yes | slot 6 |
| `anchor.leaf` | object, see below | yes | slot 6 |
| `anchor.leaf.attempt_id` | string | yes | slot 6 |
| `anchor.leaf.jti` | string | yes | slot 6 |
| `anchor.leaf.receipt_id` | string | yes | slot 6 |
| `anchor.leaf.global_sequence` | integer | yes | slot 6 |
| `anchor.leaf_index` | integer, 0-based | yes | slot 6 |
| `anchor.inclusion_path` | array of hex strings | yes, may be empty for a one-leaf tree | slot 6 |
| `anchor.beacon_round` | integer | yes | slot 6 |
| `anchor.checkpoint_signature` | `{alg, key_id, value}` | yes | slot 6 |

The Merkle slots of a revision 3 receipt:

```text
1  action                     (actor, capability_id, capability_token_ref, payload_hash)
2  {"decision": ...}
3  receiver_observation       (source_id, source_version, response_digest, recorded_at,
                               revoked_at, arrivals, submission_sealed, attempt_id, ...)
4  {"receipt_id": ..., "issued_at": ...}
5  {"signing_key_id": ...}
6  {"anchor": ...}            or {"anchor": null}
```

Two keys are involved and they are not the same key. The receipt is signed by the
issuer's key, named by `signing_key_id` in slot 5. The checkpoint is signed by the
log's key, named by `anchor.checkpoint_signature.key_id` and pinned by policy. A
verifier that accepted the issuer's key as a checkpoint key would let an issuer
mint its own log; the two are separate inputs for that reason.

### The checkpoint statement

A checkpoint signature covers exactly this object, canonicalised as UTF-8 JSON
with sorted keys and no whitespace:

```json
{"beacon_round": 1234567, "log_id": "log:transparency:example-a",
 "tree_head": "193ca7f7...", "tree_size": 4}
```

`beacon_round` is inside the statement so a checkpoint cannot be re-attributed to
another round. It is an opaque, monotonically increasing integer here: this
document does not define a beacon.

### The inclusion proof

The tree is ordered and append-only, in the shape of RFC 6962, with this
project's domain prefixes:

```text
leaf digest  = SHA-256("nti-s5-leaf-v1:"  || canonical_json(anchor.leaf))
node digest  = SHA-256("nti-s5-node-v1:"  || left || right)
odd node     = promoted unchanged (never duplicated)
```

`anchor.inclusion_path` is the list of sibling digests from the leaf upwards. A
promoted node has no sibling at its level, so the path skips that level. A
verifier consumes one path entry only where a sibling exists, requires the path
to be exhausted, and compares the result with `anchor.tree_head`. Consuming one
entry per level would accept a path built for a different tree shape, which is
the failure worth refusing.

### The trust store (policy)

`--trust-store` names a document of schema `nti.trust.accepted-logs/1`:

```json
{
  "schema": "nti.trust.accepted-logs/1",
  "policy_id": "policy:accepted-logs:2026-12",
  "accepted": [
    {
      "log_id": "log:transparency:example-a",
      "roles": ["transparency-log", "clearing-registry"],
      "checkpoint_keys": [{"key_id": "sha256:...", "public_key": "<hex>"}],
      "status": "accepted",
      "valid_from": "2026-12-01T00:00:00Z",
      "valid_until": null
    }
  ],
  "status_anchors": [
    {
      "source_id": "receiver:tool-host:example-a",
      "source_versions": ["wimse-receiver/2.1.0"],
      "max_age_seconds": 300,
      "status": "accepted"
    }
  ]
}
```

`anchor.policy_id` must equal the trust store's `policy_id`. A receipt anchored
against one policy, presented to a verifier holding another, is INCONCLUSIVE: the
two parties are not talking about the same acceptance set, and the verifier says
so instead of picking one.

### The anchor state (observation)

`--anchor-state` names a document of schema `nti.anchor.state/1`, holding what the
verifier has seen elsewhere:

```json
{
  "schema": "nti.anchor.state/1",
  "checkpoints": [
    {"log_id": "log:transparency:example-a", "tree_size": 4,
     "tree_head": "<hex>", "beacon_round": 1234567}
  ],
  "redemptions": [
    {"jti": "del-7f3a91", "attempt_id": "attempt-0001",
     "receipt_id": "5f2c1a10-...", "log_id": "log:transparency:example-a",
     "global_sequence": 88123, "beacon_round": 1234567, "tree_head": "<hex>"}
  ]
}
```

The state is what makes a single receipt answerable against a second view. It is
not a signature and carries no authority of its own; it is the verifier's record
of what it has been shown. Two deployments with different states can disagree
about the same receipt, and that disagreement is the signal that something is
being shown two different things.

## Verdict layers

Revision 3 reports four layers and one answer. The fields are additive:
`anchor_verdict` and `clearing_verdict` appear only for revision 3 receipts, so a
consumer written against revision 2 reads exactly the fields it read before.

| Field | PASS | INCONCLUSIVE | FAIL |
| --- | --- | --- | --- |
| `integrity_verdict` | bytes, root, signature and key identifier agree | a required member is absent | the bytes were changed after signing |
| `authority_verdict` | provenance present, fresh, grant in scope | provenance missing, stale, or from an unaccepted source | the grant is contradicted or the arrival conclusion is false |
| `anchor_verdict` | inclusion reaches an accepted head, checkpoint verifies under a pinned key, no conflicting view | no anchor, no policy, log or key not accepted, policy mismatch | proof does not reach the head, signature fails, two heads at one size |
| `clearing_verdict` | one token, one redemption, one place in the order | no ordering proof, or local mode with no claim | a second redemption, or the same token in two logs |
| `final_verdict` | the most severe of the layers present | | |

A definite failure outranks an unknown inside a layer, and the most severe layer
decides the answer. Exit codes are unchanged: 0 PASS, 1 FAIL, 2 INCONCLUSIVE, 64
usage.

## Decision table

| Observation | Verdict | Reason |
| --- | --- | --- |
| inclusion proof rebuilds the head | anchor PASS | the leaf is in the log the receipt names |
| inclusion proof does not rebuild the head | anchor FAIL | the leaf is not in that log |
| checkpoint signature does not verify | anchor FAIL | the head is not the log's |
| two different heads at one tree size | anchor FAIL | append-only is violated; this is equivocation |
| the same receipt under two heads | anchor FAIL | the log gave two answers for one receipt |
| log not in the accepted set | anchor INCONCLUSIVE | self-asserted, not disproved |
| checkpoint key not pinned for that log | anchor INCONCLUSIVE | unattributed, not disproved |
| `anchor.policy_id` differs from the trust store | anchor INCONCLUSIVE | anchored against another policy |
| no anchor, high-assurance | anchor INCONCLUSIVE | the claim is not established |
| no anchor, local | anchor PASS, with a note | an offline receipt may make no claim |
| second redemption of one `jti` | clearing FAIL | a duplicate is proven by the other receipt |
| the same `jti` in two logs | clearing FAIL | cross-silo duplicate |
| the same `jti`, receipt and sequence | clearing PASS, with a note | idempotent: one redemption seen twice |
| no ordering proof, high-assurance | clearing INCONCLUSIVE | single use is not established |

Duplicate redemption is FAIL and not INCONCLUSIVE because the state already names
the other receipt and its sequence. "I cannot tell" would be the wrong answer to a
question the state answered.

## Two modes

| Mode | Anchor required | Intended for |
| --- | --- | --- |
| `local` (default) | no | a deployment that issues and checks receipts inside its own boundary; offline receipts are allowed |
| `high-assurance` | yes, and it must be accepted | cross-organisational or regulated use, where a third party has to be able to check the claim without trusting the issuer |

High-assurance mode refuses to run without a trust store, because without a policy
nothing can be accepted and every anchor would be self-asserted. This is a usage
error (64), not a verdict: the verifier is being asked a question it has not been
given the means to answer.

Local mode is not a weaker mode for the same use. It is the correct mode when the
receipt never leaves the boundary and no third party needs to check it. A network
that requires anchors for receipts that never cross a boundary pays for proofs
nobody reads.

## What a deployment decides, and what the receipt claims

The receipt claims: this redemption is at this position in this log, and here is
the proof. The deployment decides: which logs count. Neither side can decide the
other's part, and the two are kept in separate inputs so that a disagreement is
visible as a disagreement rather than resolved by whichever default the tool
happened to ship with.

This document defines no default log, no default trust store, no network access,
and no operator. A verifier that shipped a default would be making the choice on
the deployment's behalf.

## Neutrality and licensing

The roles above are interfaces. Nothing in this document requires a particular
log, registry, status source or vendor, and nothing in it creates a fee,
membership or licence obligation for an implementer. Any operator that publishes a
conforming interface can be named in a deployment's trust store; the choice is the
deployment's, and the vectors demonstrate the same receipt passing under one
policy and being undecidable under another.

The specification and its vectors are published under the Community Specification
License 1.0, which grants a no-charge, royalty-free copyright and patent licence
for implementations and permits the material to be submitted to another standards
organisation. Conformance is demonstrated by the published vectors; it does not
require membership of anything.

## Conformance artifacts

| Artifact | Where |
| --- | --- |
| Nine signed receipts, policy files, states and the expected-verdict table | `Neutral-Trust-Infrastructure/interop/wimse-v3/` |
| Verifier | `nti-conformance` 0.5.0, `--mode`, `--trust-store`, `--anchor-state` |
| Schema for the anchor | to be added to the WIMSE interop fork alongside the revision 2 schema |
| Revisions 1 and 2 | unchanged, with their pinned roots and recipes |

The table in `cases.json` is asserted by the test suite and by CI, so a change to
the rules has to be a change to the table.

## Open questions

1. **Beacon.** `beacon_round` is treated as an opaque increasing integer. A shared
   ordering needs a defined beacon, or an explicit statement that the log's own
   sequence is the order.
2. **Proof format.** This document defines its own inclusion proof rather than
   referencing an existing transparency-log format. Referencing one would be
   better if the fields line up.
3. **Trust store signature.** A trust store is a local policy file with no
   signature. Whether a policy should itself be signed, and by whom, is not
   decided here.
4. **Sequence density.** `global_sequence` is not required to be gapless. Whether a
   clearing registry must publish a dense sequence, and what a gap means, is open.
5. **Checkpoint algorithm set.** One signature family is used in the vectors. The
   allowed set, and how a policy names it, is open.
6. **Withdrawal of earlier revisions.** Whether revisions 1 and 2 should be
   withdrawn once revision 3 is agreed is still open, and this document does not
   decide it.
