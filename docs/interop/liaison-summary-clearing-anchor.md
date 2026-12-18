# Liaison summary: neutral clearing anchor for receipt-based agent audit

Status: draft for review. One page, for attaching to a liaison statement or a
working-group contribution. It summarises `nti.wimse.interop/3`; the normative
description is `clearing-anchor-extension.md` in this directory.

## The problem this addresses

A signed receipt can show that an action was recorded and that the record has not
been altered. It cannot, on its own, show two things that a clearing network needs:

1. that the record was entered into a log that gives one answer to everyone, so
   the issuer cannot show different records to different parties; and
2. that a single-use grant was redeemed once, not once per silo.

Both are facts about *other* artifacts. No amount of signing on one receipt
produces them. They require an append-only log with a published head, and a
verifier willing to compare what it is shown against what it has seen.

## What revision 3 adds

Three additions, all optional per deployment:

- **A neutral anchor.** The redemption is a leaf in a transparency log. The
  receipt carries the log identifier, the signed checkpoint over the head, the
  beacon round, and an inclusion proof from its own leaf to that head. The anchor
  is committed by a sixth Merkle slot, so it cannot be added or removed after
  signing.
- **A single-use binding.** The leaf names `jti`, `attempt_id`, `receipt_id` and a
  `global_sequence`. A verifier that has seen the same `jti` under a second
  receipt, or in a second log, refuses with FAIL rather than guessing.
- **A policy input separate from the receipt.** Which logs count is a deployment
  decision recorded in an accepted-log trust store; which logs a receipt was
  anchored against is a claim recorded in the receipt. When the two disagree, the
  verifier says so.

## What a verifier reports

Four layers, reported apart so a reader can see which one refused:
`integrity_verdict` (are the bytes intact), `authority_verdict` (does the status
claim stand), `anchor_verdict` (is the redemption in an accepted log, and did that
log give one answer), `clearing_verdict` (is this the only redemption of the
token), and `final_verdict` (the most severe). Exit codes are 0 PASS, 1 FAIL,
2 INCONCLUSIVE, 64 usage.

The distinction that matters most in practice: a log the policy does not accept,
or a checkpoint key it does not pin, is **INCONCLUSIVE** — unattributed, not
disproved. Two different heads at one tree size, or a second redemption of one
token, is **FAIL** — proven, not suspected.

## Two modes, on purpose

- **local** (default): offline receipts are allowed and make no anchor claim. A
  deployment that never crosses its own boundary needs no proofs.
- **high-assurance**: an accepted anchor and a global ordering proof are required.
  Absent, the answer is INCONCLUSIVE, and the verifier refuses to run at all
  without a policy.

Making the second mode a configuration rather than a universal requirement is
deliberate: a network that demands anchors for receipts nobody else reads pays for
proofs that are never checked.

## What is offered

- A normative description with exact field bindings, the checkpoint statement, and
  the inclusion-proof rule.
- Nine signed receipts, two policy files, four observed states, and a table of
  fourteen expected verdicts, asserted by CI.
- A verifier that implements the checks, published as `nti-conformance` 0.5.0.

The material is published under the Community Specification License 1.0, which
grants a no-charge, royalty-free copyright and patent licence for implementations
and permits submission to another standards organisation. Implementing it requires
no membership, no registration and no fee, and the document names no operator.

## What is not claimed

- No claim that any particular log, registry or vendor should be used. The roles
  are interfaces; the choice is the deployment's.
- No claim that this revision is agreed, complete, or the only way to bind a
  receipt to a log.
- No claim about which body should own it. It is offered as input.

## What review would help with

1. **Beacon.** `beacon_round` is an opaque increasing integer. A shared ordering
   needs a defined beacon, or an explicit statement that the log's own sequence is
   the order.
2. **Proof format.** This revision defines its own inclusion proof (RFC 6962 shape,
   project domain prefixes) rather than referencing an existing transparency-log
   format. Referencing one would be better if the fields line up.
3. **Trust store signature.** The trust store is a local policy file with no
   signature. Whether a policy should be signed, and by whom, is undecided.
4. **Sequence density.** `global_sequence` is not required to be gapless. What a
   gap means is undecided.
5. **Checkpoint algorithm set.** One signature family is used in the vectors. The
   allowed set and how a policy names it is undecided.

Comments on any of the five are more useful than comments on the wording.
