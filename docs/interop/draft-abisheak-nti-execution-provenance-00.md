# Cryptographic Execution-Provenance Receipts for AI Agents

- **Internet-Draft:** `draft-abisheak-nti-execution-provenance-00`
- **Intended status:** Informational
- **Expires:** 18 June 2027 (recompute as 185 days from the actual submission date)
- **Author:** A. Abisheak, Open Agent Audit (NTI)
- **Date:** 15 December 2026

## Status of This Memo

This is a first-version outline, prepared for local review. It has not been
submitted to the IETF and has no standing in any IETF process. It is not an
Internet-Draft on the IETF Datatracker, and nothing in it should be read as an
IETF position, an IETF Last Call, or an adoption request.

## Abstract

Delegation profiles for AI agents establish which principal may exercise which
authority. They do not produce a portable, checkable record that a specific
action was executed and observed. The gap is operational: an agent's own
transcript is self-asserted, operational logs are local and mutable, and a
verifier without access to the deployer's systems cannot distinguish an action
that did not happen from an observation that had not yet closed.

This document defines an execution-provenance receipt: a signed record, one per
evaluated action, committing to the action requested, the decision taken, what
the receiver observed, and the receipt's own identity and issue time, bound under
a fixed Merkle root and signed with a post-quantum signature scheme. It specifies
canonicalization, fail-closed verdict semantics, and the binding of a receiver
observation to a specific attempt and window. It is complementary to delegation
work: a delegation profile governs the exercise of authority, while a receipt
records the result of that exercise.

## 1. Introduction

An agent acting on a principal's behalf produces three kinds of artefact: an
authority artefact (who may act), an execution artefact (what was done), and an
observation artefact (what a third party saw). Current agent standards work is
concentrated on the first. This document addresses the second and third, and the
binding between them.

The document is scoped narrowly on purpose. It defines one object, the receipt,
and the rules a verifier applies to it. It does not define a delegation format, a
policy language, a transport binding, or a trust framework.

Conventions: the key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY are to be
interpreted as described in RFC 2119 and RFC 8174.

## 2. Problem Statement

### 2.1 Self-asserted transcripts

An agent's log is written by the party whose conduct is in question. A record that
only its subject can produce is not evidence about that subject; it is testimony.

### 2.2 Mutable local storage

Operational logs live in storage the operator controls and can rewrite. A verifier
therefore has to trust the operator's storage, its clock, and its retention
policy, none of which is visible in the record itself.

### 2.3 Absence of evidence versus evidence of absence

A zero-arrival record means one of two different things: the action never reached
the receiver, or the observation window had not closed when the record was
written. Systems that report both as "no events" destroy the distinction at the
moment it matters. This document treats the distinction as normative (Section 7).

### 2.4 Why delegation profiles do not close this

A delegation profile can say that a capability was exercised. It cannot say what
the receiver observed, because the receiver is a different party in a different
failure domain. The observation has to be recorded where it happened and bound to
the attempt it belongs to.

## 3. Relation to WIMSE, WAG and AIMS

### 3.1 WIMSE delegation interoperability

Complementary to `draft-ezell-wimse-delegation-interop-profile`. That profile
governs delegation, redemption and in-flight action handling. This document
records the outcome of a redemption as observed by the receiver. The two can be
used together without either changing the other's state machine, and the receipt
is offered as a candidate evidence object for the interop profile to reference.

### 3.2 Agent gateway (WAG)

A gateway is the natural receiver: it sits on the path, observes arrivals, and
holds the vantage point from which a sealed window can be distinguished from an
open one. This document assumes such a receiver exists and does not require it to
be a gateway.

### 3.3 AI management systems (AIMS)

A receipt is input to a management system, not a control within it. Conformance
with a management-system standard is a property of the organisation, not of a
record, and this document does not attempt to bridge that gap.

### 3.4 Non-goals

This document does not define delegation, capability formats, policy evaluation,
transport, registry operation, key discovery, or conformance assessment.

## 4. Receipt Data Model

### 4.1 Envelope

| Field | Type | Requirement |
| --- | --- | --- |
| `format` | string | MUST be `nti.receipt.pq/4` |
| `profile` | string | MUST be a profile identifier defined by a profile specification |
| `receipt_id` | string | MUST be unique per receipt |
| `attempt_id` | string | MUST identify the attempt recorded |
| `actor` | string | the agent identifier that requested the action |
| `signer_id` | string | the party that signed; MUST identify an operator, not an agent instance |
| `decision` | string | `Allow` or `Deny` |
| `issued_at` | timestamp | when the signer issued the receipt |
| `merkle_root` | digest | as derived in Section 4.5 |
| `algorithm` | string | MUST be `ML-DSA-87` |
| `signature` | string | over the canonical envelope |

### 4.2 Action

The action object records what was requested and commits to the payload by digest
rather than by inclusion. A receipt is intended to be publishable; a payload often
is not.

### 4.3 Decision

The decision is carried as a JSON string and is a leaf in its own right, so the
commitment binds the verdict independently of the other three items.

### 4.4 Receiver observation

The observation object records what the receiver saw, when it saw it, and over
what window. Field-level requirements are in Section 7.

### 4.5 Commitment structure

Four leaves in fixed order, each `L(p) = H("nti-s5-leaf-v1:" || H(JCS(p)))`, with
`N(l, r) = H("nti-s5-node-v1:" || l || r)` and
`merkle_root = N(N(L1, L2), N(L3, L4))`:

1. `action`
2. `{"decision": decision}`
3. `receiver_observation`
4. `{"receipt_id": …, "issued_at": …}`

Leaf and node prefixes MUST be distinct. `issued_at` MUST be read from the
envelope rather than defaulted; a defaulted field makes an absent value and an
explicit null produce the same leaf.

### 4.6 Profile discrimination

A verifier MUST dispatch on `profile` before evaluating any other field, MUST NOT
infer a profile from the presence of field names, and MUST refuse an unrecognised
profile rather than fall back to base-format rules. Refusal on an unrecognised
profile produces INCONCLUSIVE, not FAIL: the receipt is not known to be wrong, it
is not known to be checkable.

## 5. Canonicalization

### 5.1 Profile

Canonicalization MUST follow RFC 8785 (JCS) with four restrictions:

1. Duplicate object keys MUST be refused at parse time, not resolved to the last
   value.
2. Integer literals MUST be within the IEEE-754 safe range of ±(2^53 − 1).
3. Non-integral numbers MUST NOT appear in a signed payload. A decimal amount MUST
   be a string.
4. Object keys MUST be sorted by UTF-16 code unit, not by Unicode code point.

### 5.2 Frozen forms

A signer renders a value once and signs those bytes, so renderings are fixed.
Timestamps are UTC with a `Z` suffix and either seconds or exactly three
fractional digits. Digests are 64 lowercase hexadecimal digits with an optional
`sha256:` prefix.

### 5.3 Diagnostic digest

A verifier SHOULD report the digest of the exact bytes it verified, so that a
disputed receipt can be diagnosed without guessing which parser or serialization
was involved.

## 6. Fail-Closed Verdicts

### 6.1 Verdicts

| Verdict | Exit | Meaning |
| --- | --- | --- |
| PASS | 0 | The condition required to proceed was established |
| FAIL | 1 | The condition was established to be absent. A finding, not an absence of one |
| INCONCLUSIVE | 2 | The condition could not be established, so the runtime MUST NOT proceed |

### 6.2 Non-collapse

A verifier MUST NOT report INCONCLUSIVE as FAIL, and MUST NOT report PASS on the
ground that no contrary evidence was found. A FAIL states what is wrong; an
INCONCLUSIVE states what is unknown. Collapsing them lets an unreachable registry
become an approved action.

An INCONCLUSIVE answers a question that was put. A question that was never put --
because an earlier check refused the document, so the later question was never
asked of these bytes -- is `NOT EVALUATED`. That is a per-check state and never a
fourth overall verdict: an overall answer of NOT EVALUATED would let a reader
treat an unasked question as an answered one.

### 6.3 Reason codes

An INCONCLUSIVE SHOULD carry a reason code, because the two repairs are
different:

| Code | When | Receiver action |
| --- | --- | --- |
| `NOT_EVALUABLE` | the evidence needed to ask the question is absent, unreadable, or could not be bound to this receipt | supply it, or hold |
| `STALE` | the evidence was read and does not describe the instant asked about: outside the freshness window, or recorded after the subject it speaks about | ask the source for a current answer |

The codes refine INCONCLUSIVE; they do not add a verdict, and they do not move a
reading. A verifier that reports only the three verdicts is conformant; a
verifier that reports a reason code MUST NOT use one to turn a FAIL into an
INCONCLUSIVE or an INCONCLUSIVE into a PASS.

A FAIL MAY carry a code as well, when a check above the refusing one was never
put to its question: the finding and the unasked question are both true of the
same document. A reader MUST decide the outcome from the verdict first, so a code
can never soften a FAIL.

### 6.4 Exit codes

Implementations that expose a process exit code SHOULD use 0, 1 and 2 as above, so
that a pipeline can distinguish a finding from an indeterminate result.

## 7. Receiver Observation Binding

### 7.1 Fields

| Field | Requirement |
| --- | --- |
| `receipt_id` | the receipt this observation belongs to; inside leaf 3 |
| `attempt_id` | the receiver's identifier for this submission attempt |
| `log_id` | the append-only log the observation came from |
| `source_id` | the vantage point that produced the answer |
| `response_digest` | digest of the canonical response |
| `recorded_at` | when the signer recorded the observation |
| `observed_through` | the instant the observation window closed |
| `revoked_at` | the instant a revocation took effect, if one was reported |
| `arrivals` | non-negative count of observed arrivals |
| `submission_sealed` | whether the window is closed and will not be extended |

### 7.2 Why `receipt_id` is inside the leaf

Carrying `receipt_id` inside the observation binds the observation to the receipt
that contains it. Without it, an observation can be lifted from one receipt and
attached to another, and the substituted receipt verifies.

### 7.3 `attempt_id` versus token reuse

A capability token is authority; an `attempt_id` is an instance. Sharing a token
across attempts is normal. Reusing an `attempt_id` for a retry of a settled
attempt is a replay claim and MUST be treated as such. A retry while the prior
attempt is still in flight is INCONCLUSIVE, because the retrying side cannot
establish whether the first attempt will land.

### 7.4 Window semantics

`observed_through` and `submission_sealed` together determine whether non-arrival
has been established. A zero count over an open window establishes nothing.

### 7.5 Zero-arrival cases

Two receipts, same receiver, same log, same attempt, both carrying
`decision: "Allow"`:

- **Case A** — `arrivals: 0`, window open at 10 s → INCONCLUSIVE, exit 2.
- **Case B** — `arrivals: 0`, `submission_sealed: true` → FAIL, exit 1.

A receipt can carry `Allow` and still fail the arrival question. A verifier MUST
report the decision and the arrival verdict separately and MUST NOT rewrite the
recorded decision.

### 7.6 Authority state

`revoked_at` is recorded relative to the action, not to the check: `recorded_at`
is when the check ran, `revoked_at` is when a revocation took effect. A verifier
that holds no revocation registry MUST report authority state as an observation
and MUST NOT adjudicate it. It MUST also state, in its output, that it establishes
arrival only.

## 8. Security Considerations

- **Signature algorithm.** ML-DSA-87 (FIPS 204). Execution evidence retained for
  years outlives classical signature security.
- **Domain separation.** Leaf and node prefixes MUST differ, so a node digest
  cannot be presented as a leaf digest.
- **Parser differentials.** Duplicate keys, number formatting and key ordering are
  the three places where two conforming JSON writers disagree. Each is addressed
  normatively in Section 5.
- **Substitution.** `receipt_id` inside the observation leaf and `attempt_id`
  uniqueness prevent observation lifting and replay respectively.
- **Offline validity is not live authority.** A verifier holds no registry, no
  execution log and no agreed clock. It MUST NOT report that an action was
  permitted.
- **Emitter completeness.** A receipt proves that a receipt exists. It does not
  prove that every action produced one. This limitation is inherent and MUST be
  stated rather than engineered away.
- **Key management.** Rotation and revocation of signing keys are out of scope
  here; a receipt whose `signer_id` key is later revoked remains verifiable as a
  historical record, and the revocation is reported, not adjudicated.

## 9. Privacy Considerations

Receipts are designed to be publishable, which makes minimisation a requirement
rather than a preference. Payloads are carried by digest, not by inclusion.
Identifiers (`actor`, `signer_id`, `log_id`, `source_id`) are pseudonymous
references, not personal data, but their combination can be linkable across
receipts. Implementations SHOULD minimise the identifier set, SHOULD NOT place
personal data in `action`, and SHOULD define a retention period for receipts
consistent with the applicable regime. A verifier does not need the payload, and
therefore does not need the personal data that a payload may contain.

## 10. Compliance Considerations

The receipt is offered as supporting evidence for record-keeping obligations, and
as an input to oversight, robustness and cybersecurity, retention and deployer
monitoring. It carries no presumption of conformity, is not a standard, and does
not discharge any obligation of a provider or deployer. Mapping an engineering
artefact to an obligation is not a legal opinion, and this section should not be
read as one.

## 11. Implementation Status

A reference verifier, a conformance schema and pinned signed artefacts exist and
are exercised in continuous integration, including a runtime negative control
that must fail. Public canonicalization and runtime-halt vectors are published
separately. The reference implementation is `ube-foundation` 0.5.1 on PyPI. This
section will be expanded with interoperability results in a later revision.

## 12. IANA Considerations

This document requests no IANA actions. A media type for the receipt format and a
registry for profile identifiers may be proposed in a later revision, once the
format has stabilised.

## 13. References

### 13.1 Normative

- RFC 2119, Key words for use in RFCs to Indicate Requirement Levels
- RFC 8174, Ambiguity of Uppercase vs Lowercase in RFC 2119 Key Words
- RFC 8785, JSON Canonicalization Scheme (JCS)
- FIPS 204, Module-Lattice-Based Digital Signature Standard

### 13.2 Informative

- `draft-ezell-wimse-delegation-interop-profile`
- WIMSE receipt schema and fixtures, PR #2 (merged, merge commit `796dfd0`) and
  PR #5 (head `c1fea58`):
  <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/2>,
  <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/5>
- Public test vectors:
  <https://github.com/abisheakp197/nti-spec/blob/main/vectors/public-test-vectors.json>
- Reference implementation:
  <https://pypi.org/project/ube-foundation/0.5.1/>

## Appendix A. Changes from Version 00

Initial version. No changes.

## Appendix B. Open Questions for the Working Group

1. Should the profile discriminator be a registered value, or remain a free-form
   string with dispatch by exact match?
2. Should the receipt carry the observation digest, or the observation itself?
   The current design carries the object, so that a reader can see what was
   observed rather than trusting a digest.
3. Is a media type needed in the first version, or can the format remain a
   profile of an existing envelope?
4. Should exit-code semantics be specified at all, or left to implementations?
