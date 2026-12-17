# AI Execution Provenance and Runtime Authorization Evidence — Cryptographic Action Receipts for Autonomous Agents

**Draft for a proposed CEN Workshop Agreement**
**Reference:** NTI-CWA-0001, version 0.1-draft, 2026-12-15
**Proposal and Terms of Reference:** [cwa-proposal-tor.md](cwa-proposal-tor.md)

## Foreword

This document is a **draft** prepared for a proposed CEN Workshop. It is not a
CEN Workshop Agreement. It has not been approved by any Workshop, by any
technical committee, or by any national standards body, and it carries no status
in the European standardisation system until a Workshop has adopted it.

It is written in the form a CWA takes, so that a Workshop begins with a text to
criticise rather than a blank template. Every clause is open to replacement by
the Workshop.

Normative verbs follow the ISO/IEC Directives, Part 2: **shall** expresses a
requirement, **should** a recommendation, and **may** a permission. They
correspond to MUST, SHOULD and MAY in the terminology of BCP 14. A statement
using **can** is descriptive, not normative.

This document is **not** a harmonised standard. It is not cited in the *Official
Journal of the European Union*, and it confers **no presumption of conformity**
with Regulation (EU) 2024/1689 or with any other Union harmonisation
legislation. Annex A maps obligations to artefacts as an engineering aid. It is
not legal advice and it is not a conformity assessment.

This document does **not** address safety. A CEN Workshop cannot deal with
safety aspects, and no clause here should be read as a safety requirement.

Attention is drawn to the possibility that some of the elements of this document
may be the subject of patent rights. The proposer is not aware of any, and the
Workshop will be asked to confirm this before approval.

## Introduction

An autonomous agent acts. Something decides whether it may act. After the fact,
somebody asks whether that decision was made, on what authority, and whether the
record of it has been altered since. This document specifies the artefact that
answers those three questions, and the rules that stop it from answering them
falsely.

The artefact is a **receipt**: a signed record, produced by the same operation
that produces the authorization verdict, carrying the verdict, the authority
state it was evaluated against, and the observation that followed. It verifies
offline, against a public key the verifier holds independently, with no access
to the system that emitted it.

Three design choices distinguish this from a log format.

**The verdict is inside the signature.** A receipt is not a log entry that
mentions a decision; it is a statement by the deciding party that this was the
decision. A record assembled after the fact by a party that did not make the
decision cannot be made to look like one.

**Absence of evidence is never a pass.** The verdict vocabulary has three
values, not two, because "we could not establish it" is a different fact from
"it is false", and collapsing the two is how an unreachable registry becomes an
approved action. Clause 8 defines the three, and Clause 9 defines when
non-arrival may be concluded.

**Two implementations must produce the same bytes.** A signature is over bytes.
Clause 10 fixes the serialization, including the cases where Python and
ECMAScript disagree by default, because a receipt that verifies in one language
and fails in another is worse than no receipt: it produces a dispute about
whether the evidence is valid instead of a dispute about the action.

The receipt format, the commitment structure and the verdict vocabulary are
implemented in the project's conformance suite and checked in continuous
integration against a shared vector set. That is the reason to standardise this
artefact now rather than describe an intention: the artefact exists, it is
implemented twice, and it has no standard to be wrong against.

## 1 Scope

This document specifies:

a) the **data model** of an action receipt, including the fields that carry the
   verdict, the authority state, and the receiver observation;
b) the **commitment structure** that reduces the four evidence items of a
   receipt to a single Merkle root, with leaf and node domain separation;
c) the **verdict vocabulary** and the fail-closed rules that map verification
   outcomes to PASS, FAIL and INCONCLUSIVE, with process exit codes;
d) the **receiver observation and zero-arrival rules**, including the conditions
   under which non-arrival may and may not be concluded;
e) the **canonicalization profile** for signed payloads, including duplicate-key
   refusal, integer and decimal rules, and frozen timestamp and digest forms;
f) **security considerations**, including the signature algorithm, key custody,
   and the distinction between the time a revocation took effect and the time a
   check observed it;
g) **conformance requirements** and a shared test-vector set.

This document does **not** specify:

- whether an action should have been authorized, or the correctness of any
  policy;
- the safety, accuracy, robustness, fairness or lawfulness of an AI system;
- identity proofing, key custody infrastructure, or hardware security module
  profiles;
- transport protocols for receipt exchange;
- conformity assessment procedures, certification schemes, or CE marking;
- retention periods, which are a matter of law and of the deployer's records
  policy.

## 2 Normative references

The following documents are referred to in the text in such a way that some or
all of their content constitutes requirements of this document. For undated
references, the latest edition of the referenced document applies.

- **RFC 8785**, *JSON Canonicalization Scheme (JCS)*. The serialization rules in
  Clause 10 are JCS with the additional restrictions stated there.
- **RFC 3339**, *Date and Time on the Internet: Timestamps*. The frozen
  timestamp form in 10.6 is a subset of this syntax.
- **FIPS 204**, *Module-Lattice-Based Digital Signature Standard*. ML-DSA-87 is
  the parameter set named in 11.1.
- **I-JSON** (RFC 7493), *The I-JSON Message Format*. The duplicate-key and
  number restrictions in 10.2 and 10.4 are I-JSON's, made mandatory.

The following are referenced for alignment and are not normative for this
document: the IETF WIMSE work on workload identity, from which the profile
identifier `nti.wimse.interop/1` takes its name, and the project specification
[NTI-1.md](../../NTI-1.md), which defines the identity, capability and audit
pillars this document's receipts are emitted within.

## 3 Terms and definitions

For the purposes of this document, the following terms and definitions apply.

**3.1**
**action**
a discrete operation with external effect, requested by an agent and evaluated
against policy before execution

**3.2**
**agent**
an autonomous software system that perceives, decides and acts

**3.3**
**attempt**
one evaluation of one action request, identified by `attempt_id`. A retried
request is a new attempt, with a new identifier

**3.4**
**authority state**
the state of the authority against which an attempt was evaluated, being either
the policy constant in force, or a revocation status obtained from a revocation
registry

**3.5**
**arrival**
an observed receipt of an action at its target, as recorded by the signer from
the receiver's response. An arrival is evidence that something happened at the
target, not proof that the intended effect occurred

**3.6**
**observation window**
the interval, closed at `observed_through`, over which the signer watched for
arrivals

**3.7**
**receipt**
a signed record produced by the same operation that produces an authorization
verdict, carrying the verdict, the authority state, and the receiver observation

**3.8**
**receiver observation**
what the signer observed at the target, recorded as a mode, a reason code, a
source identifier and a response digest. Called `receiver_observation` in the
`nti.wimse.interop/1` profile and `observed_status` in the base
`nti.receipt.pq/4` format; the two names denote one object, and an
implementation shall use the name its declared profile requires

**3.9**
**revocation time**
the instant at which a revocation took effect, recorded as `revoked_at`, as
distinct from the instant at which a check observed it, recorded as
`recorded_at`

**3.10**
**signer**
the party that holds the issuer key and signs the receipt. The signer is not the
agent. In the reference architecture the signer is a sidecar that holds the key
the agent never sees

**3.11**
**submission sealed**
the state of an observation window that has closed and will not be extended. A
zero-arrival conclusion requires a sealed window

**3.12**
**verdict**
one of PASS, FAIL or INCONCLUSIVE, being the outcome of receipt verification as
defined in Clause 8

Note to entry: the runtime gate defined in [NTI-1.md](../../NTI-1.md) uses a
different three-value vocabulary, PASS, DENY and INCONCLUSIVE, for a different
question — whether the runtime may proceed. A verifier verdict answers "is this
receipt sound evidence?"; a gate verdict answers "may this action proceed?".
Implementations shall not use one vocabulary for the other, and a document that
reports "DENY" from a receipt verifier is reporting something the verifier does
not produce.

## 4 Symbols and abbreviated terms

| Term | Meaning |
| --- | --- |
| JCS | JSON Canonicalization Scheme (RFC 8785) |
| ML-DSA-87 | Module-Lattice-Based Digital Signature Algorithm, parameter set 87 (FIPS 204) |
| PQC | Post-Quantum Cryptography |
| SHA-256 | Secure Hash Algorithm 2, 256-bit output |
| SDO | Standards Development Organisation |
| CWA | CEN Workshop Agreement |

In the formulas of Clause 7, `‖` denotes concatenation of byte strings, and
`H` denotes SHA-256.

## 5 Conventions

### 5.1 Field presence

A field that is present and `null` states that the value is absent, and is
different from a field that is omitted. An implementation shall not treat an
omitted field as `null`, and a verifier shall refuse a receipt that omits a
mandatory field rather than assume a value for it.

### 5.2 Identifier form

Identifiers are opaque strings. This document does not constrain their internal
structure, and a verifier shall compare them as exact byte sequences after
canonicalization, never by prefix, case folding or normalisation.

### 5.3 Time

All timestamps are UTC, use the frozen form of 10.6, and carry the `Z` suffix.
Local time, offsets and non-frozen precision are refused.

### 5.4 Digest form

All digests in receipt payloads use the frozen form of 10.7: `sha256:`
followed by 64 lowercase hexadecimal digits. A bare hexadecimal digest is
refused in a receipt payload. NTI-1 §3.4 audit events use a bare hexadecimal
form for historical reasons; implementations should migrate those events to the
frozen form, and a receipt shall not adopt the older form.

## 6 Receipt data model

### 6.1 General

A receipt is a JSON object. It has an envelope, four evidence items, and a
commitment to those items. The format identifier is `nti.receipt.pq/4`. The
profile identifier is `nti.wimse.interop/1`.

A receipt shall conform to the field set in 6.2 to 6.6. A receipt may carry
additional fields inside `action`, `receiver_observation` and `authority`,
provided they are covered by the canonicalization rules of Clause 10 and by the
signature. A receipt shall not carry additional top-level fields unless the
declared profile defines them.

### 6.2 Envelope

| Field | Type | Requirement |
| --- | --- | --- |
| `format` | string | shall be `nti.receipt.pq/4` |
| `profile` | string | shall be a profile identifier this document defines, currently `nti.wimse.interop/1` |
| `receipt_id` | string | shall be unique per receipt; shall not be reused after key rotation |
| `attempt_id` | string | shall identify the attempt this receipt records |
| `actor` | string | the agent identifier that requested the action |
| `signer_id` | string | the party that signed; shall identify an operator, not an agent instance |
| `decision` | string | shall be `Allow` or `Deny` |
| `issued_at` | timestamp | when the signer issued the receipt; required, and read rather than defaulted when leaf 4 is derived (7.2) |
| `merkle_root` | digest | as derived in Clause 7 |
| `algorithm` | string | shall be `ML-DSA-87` |
| `signature` | string | as defined in 10.9 |

The arrival count, the observation window and the anchor are carried **inside**
`receiver_observation` (6.5), not in the envelope. Placement is not cosmetic:
leaf 3 commits to that object, so a field moved out of it leaves the commitment
while still appearing in the receipt.

A verifier shall refuse a receipt whose `format` it does not implement, and
shall not fall back to another format's rules. A verifier shall refuse a receipt
whose `profile` it does not implement, and shall not fall back to base-format
rules. Refusal on an unrecognised profile produces INCONCLUSIVE, not FAIL: the
receipt is not known to be wrong, it is not known to be checkable.

### 6.3 Action leaf

The `action` object records what was requested, and commits to the payload by
digest rather than by inclusion.

| Field | Type | Requirement |
| --- | --- | --- |
| `operation` | string | the operation requested |
| `action_payload_sha256` | digest | digest of the canonical action payload, in frozen form |
| `resource` | string | optional; the resource reference the operation targeted |

An implementation should not place the action payload itself in the receipt. The
receipt is designed to be publishable; a payload often is not.

### 6.4 Decision leaf

The decision leaf is the value of the top-level `decision` field, as a JSON
string. It is a leaf in its own right so that the commitment structure of Clause
7 binds the verdict independently of the other three items.

### 6.5 Observation leaf

The observation object is named `receiver_observation` under the
`nti.wimse.interop/1` profile.

| Field | Type | Requirement |
| --- | --- | --- |
| `reported_mode` | string | shall be one of `policy_constant`, `none`, `not_attempted`, or a value the profile defines |
| `reason_code` | string | shall be a value from the closed set the profile defines, including `active`, `revoked`, `unknown` and `not_attempted` |
| `source_id` | string or `null` | the vantage point that produced the answer; `null` when no answer was obtained |
| `response_digest` | digest or `null` | digest of the canonical response, in frozen form; `null` when there was no response |
| `receipt_id` | string | the receipt this observation belongs to; inside leaf 3, so lifting the observation onto another receipt breaks the root |
| `attempt_id` | string | the receiver's identifier for this submission attempt; distinct per retry even when the token is shared |
| `log_id` | string or `null` | the append-only log the observation came from, so two observations can be compared as a sequence |
| `recorded_at` | timestamp | when the signer recorded the observation |
| `observed_through` | timestamp | the instant the observation window closed |
| `arrivals` | integer | non-negative count, within the safe integer range of 10.4 |
| `submission_sealed` | boolean | whether the window is closed and will not be extended |
| `revoked_at` | timestamp or `null` | the instant a revocation took effect, if the authority reported one (6.6) |

### 6.6 Authority state

Authority state is **not** a leaf of its own. It is carried inside
`receiver_observation`, so leaf 3 commits to it: `source_id` names the authority
consulted, and `revoked_at` records when a revocation took effect.

| Field | Type | Requirement |
| --- | --- | --- |
| `source_id` | string or `null` | the authority consulted for revocation status, or `null` when the policy constant was the sole authority |
| `revoked_at` | timestamp or `null` | the instant the revocation took effect, if the authority reported one |

A separate authority leaf was considered and rejected. It would let an
implementation omit the field from the observation while still committing to it
elsewhere, and the omission is exactly what a reader needs to see.

`revoked_at` is **not** the instant the check ran. That instant is `recorded_at`.
The two are different facts and both are required for retroactive adjudication:
a decision taken at 08:57 was taken against an authority revoked at 08:55 even
though no check had observed the revocation. Clause 8.3 makes this a FAIL
condition.

### 6.7 Field constraints summary

A receipt shall satisfy all of the following, and a verifier shall refuse one
that does not:

1. `format` and `profile` are recognised.
2. `decision` is `Allow` or `Deny`.
3. `algorithm` is `ML-DSA-87`.
4. Every `*_at` field is a frozen timestamp, or `null` where permitted.
5. Every `*_digest`, `*_hash` and `*_root` field is a frozen digest, or `null`
   where permitted.
6. `arrivals` is an integer in the safe range and is not negative.
7. `merkle_root` recomputes from the four leaves of Clause 7.
8. No object in the receipt contains a duplicate key.
9. The signature verifies over the canonical form of 10.9.

### 6.8 Profiles

This document defines one profile, `nti.wimse.interop/1`, which fixes the
observation object name as `receiver_observation` and fixes the reason-code set
in 6.5.

A future profile may rename the observation object or extend the reason-code
set. A profile shall not remove a field, change a type, or alter the commitment
structure of Clause 7, because those changes would make a receipt unverifiable
by a party that implements only this document.

## 7 Merkle root derivation

### 7.1 Purpose

The four evidence items of a receipt are reduced to one 32-byte root so that an
external anchor — a ledger entry, a published head, a countersignature by a third
party — commits to all four at once. The root is a convenience for anchoring and
a compact inclusion handle. It is **not** an additional integrity boundary: the
signature in 10.9 covers the whole envelope, including the root. A party that
verifies only the root has verified nothing about who produced it.

### 7.2 Leaf derivation

Four leaves are derived, in this fixed order:

| Leaf | Payload |
| --- | --- |
| 1 | the `action` object (6.3) |
| 2 | `{"decision": decision}` |
| 3 | the `receiver_observation` object (6.5) |
| 4 | `{"receipt_id": receipt_id, "issued_at": issued_at}` |

Each leaf is a two-step hash:

```text
inner(payload) = H( UTF8( JCS_strict(payload) ) )
L(payload)     = H( "nti-s5-leaf-v1:" ‖ inner(payload) )
```

The first step hashes the canonical bytes of the payload. The second applies the
leaf domain prefix to the raw 32-byte digest, so that a digest of a payload
cannot be confused with a digest of two child digests.

Leaves are bound to their position by the fixed order and by the distinct shape
of each payload, not by a name inside the preimage. Leaf 4 reads `issued_at`
from the envelope rather than defaulting it: `receipt.get("issued_at")` makes an
absent field and an explicit `null` produce the same leaf, which lets two
different documents share one commitment.

### 7.3 Node derivation

```text
N(left, right) = H( "nti-s5-node-v1:" ‖ left ‖ right )
```

where `left` and `right` are 32-byte digests, not hexadecimal text.

The distinct leaf and node prefixes prevent a second-preimage attack in which a
node digest is presented as a leaf digest, or the reverse. A construction
without domain separation allows an internal node to be passed off as a leaf,
which is the standard weakness of naive Merkle trees and the reason RFC 6962
specifies prefixes.

### 7.4 Root

The tree has a fixed shape over four leaves. No promotion rule is needed and no
tree shape is negotiated:

```text
root = N( N(L(action), L(decision)), N(L(observation), L(identity)) )
```

`merkle_root` is `sha256:` followed by the lowercase hexadecimal encoding of
`root`.

Because the shape is fixed and each leaf has a distinct payload shape, the root
is a function of the four evidence items and of nothing else. Two receipts with
the same root have the same four items.

### 7.5 Anchoring

A root that nobody else holds proves nothing about completeness. An
implementation should publish or witness `merkle_root` together with `log_id`
outside the receipt's own storage, and a verifier should record the anchor it
used. Truncation detection depends on the anchor, not on the tree: a record set
with a receipt removed still has a valid tree over the receipts that remain.

## 8 Fail-closed verdicts

### 8.1 General

A verifier produces exactly one verdict for one receipt. The verdict is a
statement about the receipt, not about the action, the agent, or the system.

**PASS** — the receipt is sound evidence of what it states.
**FAIL** — the receipt is present and is wrong, or the claim it makes is false.
**INCONCLUSIVE** — the receipt cannot be established as sound or as wrong.

The distinction between FAIL and INCONCLUSIVE is the point of the vocabulary.
FAIL is a finding. INCONCLUSIVE is the absence of one. A verifier that returns
FAIL when it could not complete a check has converted "unknown" into "known",
which is exactly the error the fail-closed rules exist to prevent.

### 8.2 PASS

A verifier shall return PASS only when **all** of the following hold:

1. `format` and `profile` are recognised.
2. The receipt parses under 10.2, with no duplicate key, no unsafe integer, no
   non-integral number, and no invalid Unicode.
3. Every field constraint in 6.7 is satisfied.
4. The signature verifies under the key the verifier holds for `signer_id`.
5. `merkle_root` recomputes from the four leaves.
6. `submission_sealed` is `true`.
7. `arrivals` is at least 1.
8. If `revoked_at` is present, it is later than `recorded_at`, or `decision` is
   `Deny`.

### 8.3 FAIL

A verifier shall return FAIL when any of the following is established:

1. The signature does not verify against the key held for `signer_id`.
2. `merkle_root` does not recompute from the leaves.
3. `submission_sealed` is `true` and `arrivals` is 0 — zero arrivals over a
   closed window is a finding, not a gap.
4. `revoked_at` is present, is not later than `recorded_at`, and `decision` is
   `Allow` — the receipt records an allowance taken against an authority already
   revoked.
5. A field constraint in 6.7 is violated in a way that makes the receipt
   internally inconsistent, including a `decision` outside the permitted set, an
   `algorithm` other than `ML-DSA-87`, or a negative `arrivals`.
6. The receipt is a duplicate: the same `receipt_id` was presented for a
   different attempt.

### 8.4 INCONCLUSIVE

A verifier shall return INCONCLUSIVE when any of the following holds and no FAIL
condition is established:

1. `format` or `profile` is not recognised.
2. The signature cannot be checked because the verifier holds no key for
   `signer_id`, or the key's validity window does not cover `recorded_at`.
3. `submission_sealed` is `false`, and `arrivals` is 0 — non-arrival is not
   established while the window is open.
4. A mandatory field is absent.
5. The receipt references an authority whose status could not be obtained, and
   the receipt does not record an authority decision — the `unknown` case of
   9.2.
6. `revoked_at` is present but `recorded_at` is absent, so the ordering in 8.3
   item 4 cannot be evaluated.

### 8.5 Precedence

FAIL takes precedence over INCONCLUSIVE. A receipt with a broken signature and
an unsealed window is FAIL, because the signature failure is established. A
verifier shall evaluate all FAIL conditions it can before returning
INCONCLUSIVE, and shall not stop at the first INCONCLUSIVE condition while an
established FAIL condition remains unchecked.

### 8.6 Exit codes

A command-line verifier shall use these process exit codes. They are part of the
interface, because they are what a script, a pipeline or an assessor's harness
reads:

| Verdict | Exit code |
| --- | --- |
| PASS | 0 |
| FAIL | 1 |
| INCONCLUSIVE | 2 |
| usage error, I/O error, missing input file | 3 |

Exit code 3 is not a verdict. A caller that treats 3 as a pass, or as a fail,
has misread the interface: nothing was verified.

### 8.7 The runtime gate vocabulary

The runtime gate specified in [NTI-1.md](../../NTI-1.md) returns PASS, DENY or
INCONCLUSIVE, answering whether the runtime may proceed. That vocabulary is not
this one. `DENY` in a gate means the runtime must not proceed and the reason is
established; `FAIL` here means the receipt is wrong. A gate `INCONCLUSIVE` and a
verifier `INCONCLUSIVE` share a meaning — the condition could not be
established, so the runtime must not proceed — but they are produced by
different components about different questions.

A conforming implementation shall not emit a receipt-verifier verdict of `DENY`,
and shall not emit a gate verdict of `FAIL`.

## 9 Receiver observation and zero-arrival rules

### 9.1 What the observation records

The observation records what the signer saw at the target. It does not record
what the receiver attests. Under this document the receiver does not countersign;
the signer carries the receiver's response digest inside its own signature. That
is weaker than a countersigned effect receipt and stronger than an unsigned
claim: the signer cannot alter the observation after signing, but the signer
still chooses which observation to record.

An implementation shall not describe a `receiver_observation` as a receiver
attestation.

### 9.2 Three refusals that look alike

Three states produce `decision` = `Deny` and can be otherwise indistinguishable:

| `reported_mode` | `reason_code` | `source_id` | Meaning |
| --- | --- | --- | --- |
| `not_attempted` | `not_attempted` | `null` | no check was made — a gap in the signer's process |
| `none` | `unknown` | `null` | a check was made and produced nothing — a gap in the authority's answer |
| `policy_constant` | `revoked` | set | the authority decided — a finding |

The signed `(reported_mode, reason_code)` pair is the only thing that separates
them. An implementation shall preserve the distinction; an implementation that
collapses `not_attempted` and `unknown` has destroyed the ability of a later
reader to tell an operational gap from an authority decision.

### 9.3 Zero arrivals

An arrival count of zero has two possible meanings and the receipt shall
distinguish them:

- **Window open** (`submission_sealed` = `false`): nothing has arrived *yet*. The
  verifier returns INCONCLUSIVE. Concluding non-arrival from an open window is
  the error this rule exists to prevent, because the arrival may be in flight.
- **Window sealed** (`submission_sealed` = `true`): nothing arrived. The verifier
  returns FAIL. The observation window is closed and the claim that the action
  reached its target is false.

A signer shall not seal a window it intends to extend. A sealed window is a
promise that no further arrival will be recorded for that attempt.

### 9.4 Observation window bounds

`observed_through` shall not be earlier than `recorded_at`. A window that closes
before the receipt is recorded is not a window.

An implementation should choose a window long enough that a normal network delay
cannot produce a false zero-arrival finding, and should record the window length
in the deployment's documentation, because a FAIL under 9.3 is a claim about the
target and will be challenged.

## 10 Canonicalization

### 10.1 General

The signature is over bytes. Two implementations that serialize the same
document differently produce two signatures that each verify only on their own
side, and a receipt that verifies in Python and fails in Node is worse than no
receipt: it converts a question about the action into a question about the
evidence.

The profile is RFC 8785 (JCS) with the additional restrictions in 10.2, 10.4 and
10.6 to 10.8. Where this clause and RFC 8785 differ, this clause applies to
signed receipt payloads.

### 10.2 Parsing

A parser shall reject, at parse time:

1. **a duplicate object key** — a parser that keeps the last value silently
   accepts two documents that sign differently;
2. **`NaN`, `Infinity` and `-Infinity`** — these are not JSON values;
3. **an integer literal outside the IEEE-754 safe range** of ±(2^53 − 1);
4. **a string that is not well-formed Unicode**, including a lone surrogate,
   which cannot be encoded in UTF-8 and therefore cannot be signed;
5. **a leading byte-order mark** — JCS input is UTF-8 without one;
6. **trailing content after the value.**

Rejection is not a verdict. A document that fails to parse cannot be verified,
and the verifier returns FAIL when the document is the receipt under examination
and INCONCLUSIVE when it is a document the receipt refers to.

### 10.3 Object key order

Object keys shall be sorted by **UTF-16 code unit**. A sort by Unicode code
point is a different order and is not conforming: the two disagree for keys
containing characters above U+FFFF, because UTF-16 encodes them as surrogate
pairs whose code units sort below U+E000–U+FFFF. Python's default sort is by
code point; ECMAScript's default is by code unit. One of them is wrong here.

### 10.4 Numbers

1. An **integer literal** shall be within the safe range ±(2^53 − 1). A larger
   integer literal is refused, because a parser with arbitrary precision and a
   parser with binary64 read it as different values.
2. A **non-integral number** shall not appear in a signed receipt payload. An
   amount, a rate or a ratio shall be a decimal string under 10.8.
3. A **float literal that is integral** (`1.0`, `1e20`) is permitted and is
   serialized in the ECMAScript `Number::toString` form: `1`, and
   `100000000000000000000` respectively.
4. `-0` is serialized as `0`.

Rule 2 is the one that prevents the most disputes. A binary float has no
canonical decimal form across languages, and a monetary amount is not a binary
float. An implementation that needs to carry `2500.50` carries `"2500.50"`.

### 10.5 Strings

Strings are escaped minimally: `"` and `\`, the short forms `\b \t \n \f \r`,
and lowercase `\u00xx` for other control characters below U+0020. The solidus is
not escaped. Non-ASCII characters are emitted as UTF-8, not as `\u` escapes.

### 10.6 Frozen timestamps

A timestamp field shall match:

```text
YYYY-MM-DDTHH:MM:SSZ        or        YYYY-MM-DDTHH:MM:SS.mmmZ
```

That is: UTC, `Z` suffix, and either no fractional seconds or exactly three
digits. An offset form (`+00:00`), a space instead of `T`, a lowercase `z`, and
any other fractional precision are refused.

The reason is that one instant has several spellings and a signature admits one.
`2026-12-07T09:00:00Z` and `2026-12-07T09:00:00+00:00` are the same instant and
different bytes.

A signer shall freeze timestamps before computing the signature, not after, and
shall not reformat a timestamp after signing.

### 10.7 Frozen digests

A digest field shall match `sha256:` followed by exactly 64 lowercase
hexadecimal digits. Uppercase, a bare hexadecimal string, and surrounding
whitespace are refused. The algorithm prefix is mandatory so that a verifier
cannot be induced to compare digests produced by different hash functions.

### 10.8 Frozen decimals

A decimal field shall be a **string** matching `-?(0|[1-9][0-9]*)(\.[0-9]+)?`:
no exponent, no leading zeros, and a scale the profile bounds. It shall not be a
JSON number.

### 10.9 Signing input

The signature is ML-DSA-87 over the canonical form of the receipt with the
`signature` field removed, prefixed with a domain separation string:

```text
signing_input = "nti-receipt-sign-v1:" ‖ UTF8( JCS_strict(receipt without "signature") )
```

The `signature` value in the receipt is `ml-dsa-87:` followed by the base64url
encoding of the signature bytes without padding.

A signer shall compute the signing input from the exact byte string it
transmits. A verifier shall recompute it from the received bytes and shall not
re-canonicalize a parsed object into a different form and then compare — that
would verify a document the verifier constructed rather than the one it
received.

### 10.10 Conformance vectors

The canonicalization rules in 10.2 to 10.8 are testable against a shared vector
set maintained with this document's conformance suite. A claim of conformance
shall be supported by running that set, or an equivalent, through at least two
implementations in different languages and reporting agreement case by case.

The following example computes the four leaves and the root for the receipt in
Annex B, and is executable:

```python
import hashlib
import sys
from pathlib import Path

for base in [Path.cwd(), *Path.cwd().parents]:
    if (base / "conformance" / "jcs_strict.py").exists():
        sys.path.insert(0, str(base / "conformance"))
        break
import jcs_strict

LEAF_PREFIX = b"nti-s5-leaf-v1:"
NODE_PREFIX = b"nti-s5-node-v1:"

action = {
    "operation": "invoke",
    "action_payload_sha256": "sha256:1f0c4b7a93d2e65f8a1b0c3d4e5f60718293a4b5c6d7e8f9012345678abcdef",
}
observation = {
    "reported_mode": "policy_constant",
    "reason_code": "active",
    "source_id": "policy:nti-interop",
    "response_digest": "sha256:2a7f1c9e4b8d0356a1c2e3f40516273849a5b6c7d8e9f0a1b2c3d4e5f6071829",
    "recorded_at": "2026-12-07T09:00:00Z",
    "observed_through": "2026-12-07T09:00:10Z",
    "revoked_at": None,
    "arrivals": 1,
    "submission_sealed": True,
    "log_id": "log-0001",
    "attempt_id": "att-20261207-0001",
}
receipt_id = "6f1c0a52-2d5b-4c0e-9b2f-3f9a1b7c8d40"
issued_at = "2026-12-07T09:00:00Z"


def leaf(payload):
    inner = hashlib.sha256(jcs_strict.canonicalize_strict(payload).encode("utf-8")).digest()
    return hashlib.sha256(LEAF_PREFIX + inner).digest()


def node(left, right):
    return hashlib.sha256(NODE_PREFIX + left + right).digest()


leaves = [
    leaf(action),
    leaf({"decision": "Allow"}),
    leaf(observation),
    leaf({"receipt_id": receipt_id, "issued_at": issued_at}),
]
root = node(node(leaves[0], leaves[1]), node(leaves[2], leaves[3]))
merkle_root = "sha256:" + root.hex()
assert merkle_root == "sha256:020550d94a9ad5d9cb179b3f39e43a603a3ae337d7a8abee10d7d939799af1d2"
assert len(leaves[0]) == 32
assert leaf(observation) != leaf(dict(observation, arrivals=0))
print("merkle_root", merkle_root)
```

## 11 Security considerations

### 11.1 Signature algorithm

Receipts are signed with ML-DSA-87 (FIPS 204), a NIST category 5 post-quantum
signature scheme. The choice is made at the format level rather than left to
profiles because a receipt is long-lived evidence: a receipt signed today may be
examined in twenty years, and an examiner cannot re-sign it.

A verifier shall refuse an algorithm identifier it does not implement. It shall
not substitute a weaker algorithm, and it shall not accept a receipt whose
`algorithm` field disagrees with the key material it holds.

ML-DSA-87 is not a hedge against a compromised signer. A party holding the key
can produce a valid receipt for anything. The signature establishes who signed,
not that the signer was honest.

### 11.2 Key custody

The signer key should be held by a component the agent cannot reach. In the
reference architecture it is held by a sidecar that signs on the agent's behalf
and never exposes the key to the agent. The threat this addresses is prompt
injection that persuades an agent to exfiltrate credentials: an agent that never
holds the key cannot leak it.

A receipt whose signature was produced by the agent's own key, rather than by an
issuer key held elsewhere, is not a receipt under this document. The distinction
matters because an agent key is exactly the thing an attacker who controls the
agent already has.

### 11.3 Revocation time

`revoked_at` and `recorded_at` are different facts and both are needed.

Without `revoked_at`, a receipt records only when the signer looked. A decision
taken at 08:57 against an authority revoked at 08:55 looks sound, because the
check ran and the answer was still cached. With `revoked_at`, the receipt
records when the revocation took effect, and 8.3 item 4 makes the receipt a FAIL.

An implementation shall not infer `revoked_at` from the time of the check. If the
authority does not report an effective time, the field is `null` and the receipt
records that the effective time is unknown.

### 11.4 Downgrade and fallback

A verifier shall not fall back to base-format rules when a profile is
unrecognised, and shall not fall back to a weaker algorithm when a signature
does not verify. Both fallbacks convert a refusal into an acceptance.

### 11.5 Replay and reuse

`receipt_id` shall be unique and shall not be reused after a key rotation.
`attempt_id` shall identify the attempt, so that a retried request is a new
attempt with a new identifier. A verifier that sees one `receipt_id` presented
for two different attempts returns FAIL under 8.3 item 6.

A receipt is not a bearer token. It establishes that a decision was made; it
does not authorize a future action, and an implementation shall not accept a
receipt as an authorization.

### 11.6 Truncation and completeness

Nothing in a receipt proves that other receipts exist. A record set with a
receipt removed still has a valid tree over what remains. Completeness requires
an anchor: a root, a length, or a witnessed head held by a party other than the
emitter. A verifier should report the anchor it used, and an assessor should ask
for one, because a receipt set presented without an anchor establishes nothing
about the actions that are not in it.

### 11.7 Canonicalization as an attack surface

Every rule in Clause 10 exists because a lenient parser accepts two documents
that a strict one distinguishes. A verifier that canonicalizes a *reconstructed*
object rather than the received bytes verifies its own construction. A verifier
that accepts duplicate keys verifies whichever value its parser kept. A verifier
that accepts an unsafe integer verifies a number that a different parser reads
differently.

An implementation should therefore verify from received bytes, and should log
the canonical form it hashed, so that a disputed receipt can be diagnosed
without guessing which parser was involved.

### 11.8 What this document does not establish

A PASS establishes that the receipt is sound evidence of what it states. It does
**not** establish any of the following, and an implementation shall not claim it
does:

- that the action was lawful, safe, or correct;
- that the emitter evaluated every action, or emitted a receipt for every
  evaluation;
- that a human reviewed the decision — only that a decision was recorded and
  bound;
- that `signer_id` maps to a natural or legal person;
- that the receiver executed the effect, or that no unlogged side effect
  occurred;
- that the record was retained for any period;
- that the system conforms with any law, including Regulation (EU) 2024/1689.

### 11.9 Personal data

A receipt can contain personal data: an actor identifier, a resource reference,
a response digest. An implementation should minimise the fields it places in a
receipt, should not place request or response bodies in one, and should treat a
receipt store as a personal-data processing system subject to the applicable
regime. A receipt is designed to be publishable; a payload is not.

## 12 Conformance

An implementation conforms with this document if it satisfies all of the
following.

1. It emits receipts that satisfy Clause 6 and Clause 7.
2. It computes and verifies signatures as specified in 10.9.
3. It produces the verdicts of Clause 8, with the precedence of 8.5 and the exit
   codes of 8.6.
4. It applies the observation and zero-arrival rules of Clause 9.
5. It implements the canonicalization profile of Clause 10 and agrees, case by
   case, with the shared vector set in at least one implementation in another
   language.

An implementation that emits receipts but does not verify them conforms only as
an emitter, and shall say so. An implementation that verifies but does not emit
conforms only as a verifier.

A claim of conformance shall name the clauses implemented, the version of the
vector set used, and the other implementations it was compared against. A claim
that does not name these is not a conformance claim.

## Annex A (informative) Mapping to Regulation (EU) 2024/1689

This annex is an engineering aid. It is not legal advice, it is not a conformity
assessment, and it establishes no presumption of conformity. Article text is
paraphrased; the Regulation is authoritative.

Article 40(1) attaches a presumption of conformity only to harmonised standards
whose references are published in the *Official Journal*. This document has no
such status and claims none.

| Obligation | What the law requires (paraphrase) | Artefact in this document | What it does not establish |
| --- | --- | --- | --- |
| **Article 12(1)** | Technically allow automatic recording of events over the system's lifetime | A receipt per evaluated action, with `receipt_id`, `attempt_id` and `signer_id` in the signed envelope | That the emitter recorded every action; completeness is an emitter property |
| **Article 12(2)(a)** | Identify situations presenting a risk, or preceding a substantial modification | `decision` and `receiver_observation.reason_code` inside the signature | Risk classification itself, which belongs to the provider's risk management system |
| **Article 12(2)(b)** | Facilitate post-market monitoring | `observed_through` and `submission_sealed` | Any monitoring process; this document specifies an artefact, not a process |
| **Article 12(2)(c)** | Support monitoring by the deployer | `receiver_observation` bound to `attempt_id` | The deployer's organisational workflow |
| **Article 12(3)(a)–(d)** | Minimum per-use fields: start and end time, reference database, input data, identity of verifiers | `action.action_payload_sha256`, `recorded_at`, `observed_through`, `signer_id`, committed by `merkle_root` | Completeness of field content, which is implementation-specific; mapping an identifier to a person is out of scope |
| **Article 14** | Human oversight, with the ability to intervene | A recorded and signed `decision`, bound to the observation, with `revoked_at` for authority state | That a human actually reviewed anything. A receipt proves a decision was recorded, not who made it |
| **Article 15** | Accuracy, robustness and cybersecurity | ML-DSA-87 signatures, domain separation, canonicalization rules, and tamper-evidence of the record | Accuracy or robustness of the AI system. This document secures the evidence, not the model |
| **Article 19** | Providers retain logs for at least six months | `merkle_root`, `log_id` and a sealed window, verifiable offline | Any retention schedule; retention is a deployment and legal obligation |
| **Article 26(6)** | Deployers retain logs for at least six months | The same artefacts, from the deployer's signer | That the deployer kept them |
| **Article 40** | Harmonised standards confer presumption of conformity | Nothing. This document is not a harmonised standard | Any presumption of conformity |

### A.1 The three claims an assessor can test

1. **Binding** — the verdict inside the receipt is the verdict the signer
   produced for that attempt, because the signature covers it and the
   `merkle_root` commits to it.
2. **Non-repudiation** — the receipt was signed by the party named in
   `signer_id`, verifiable offline against a key held independently.
3. **Tamper-evidence** — altering any field, or removing a receipt from an
   anchored set, is detectable.

### A.2 The three claims an assessor cannot test from receipts alone

1. That every action produced a receipt.
2. That a human exercised the oversight Article 14 requires.
3. That the system is conformant, safe or lawful.

An assessment that needs those three things needs more than this document, and
an implementation that implies otherwise is overclaiming.

## Annex B (informative) Worked example

A receipt for one allowed invocation, with the values used in 10.10. The field
placement is the one the `nti.wimse.interop/1` projection ships: the arrival
count, the window, the anchor and the authority state live inside
`receiver_observation`, and `issued_at` sits in the envelope.

```json
{
  "format": "nti.receipt.pq/4",
  "profile": "nti.wimse.interop/1",
  "receipt_id": "6f1c0a52-2d5b-4c0e-9b2f-3f9a1b7c8d40",
  "attempt_id": "att-20261207-0001",
  "actor": "agent:browser-01@org:example-lab",
  "signer_id": "org:example-lab",
  "decision": "Allow",
  "issued_at": "2026-12-07T09:00:00Z",
  "action": {
    "operation": "invoke",
    "action_payload_sha256": "sha256:1f0c4b7a93d2e65f8a1b0c3d4e5f60718293a4b5c6d7e8f9012345678abcdef"
  },
  "receiver_observation": {
    "reported_mode": "policy_constant",
    "reason_code": "active",
    "source_id": "policy:nti-interop",
    "response_digest": "sha256:2a7f1c9e4b8d0356a1c2e3f40516273849a5b6c7d8e9f0a1b2c3d4e5f6071829",
    "recorded_at": "2026-12-07T09:00:00Z",
    "observed_through": "2026-12-07T09:00:10Z",
    "revoked_at": null,
    "arrivals": 1,
    "submission_sealed": true,
    "log_id": "log-0001",
    "attempt_id": "att-20261207-0001"
  },
  "merkle_root": "sha256:020550d94a9ad5d9cb179b3f39e43a603a3ae337d7a8abee10d7d939799af1d2",
  "algorithm": "ML-DSA-87",
  "signature": "ml-dsa-87:BASE64URL_WITHOUT_PADDING"
}
```

The signature value above is a placeholder. The root is not: it is the value the
code in 10.10 computes from the four leaves, and a conforming implementation
that derives a different root from this receipt has a defect.

The leaf digests for this example are:

| Leaf | Digest |
| --- | --- |
| 1 `action` | `1863cca04faec50115796c5bfddae9e9097f6a687cd246895975dd6256c6b174` |
| 2 `decision` | `95ca7cbf5ba95eaacd1f9c253fdba47372731c5843be7239c784b1fb7de6d7f5` |
| 3 `observation` | `4899c99105ed015abfad25a2a3934dc8a7f74026a37c5e6234072f96d0199a92` |
| 4 `identity` | `61afd2b073d2e16ebd0a4e889c1350e8089e85ad67cc838c070399febfd44fb1` |

And the two internal nodes:

| Node | Digest |
| --- | --- |
| `N(action, decision)` | `c136b04209e56c80eaf198946b8c341b76a00027adc319cc3ee6d203d5fa80a4` |
| `N(observation, identity)` | `d1def9e5701553baa9be9284e4ffe89a8cd57eab62309eb137f8a0bf3157a939` |

## Bibliography

- [1] RFC 8785, *JSON Canonicalization Scheme (JCS)*.
- [2] RFC 3339, *Date and Time on the Internet: Timestamps*.
- [3] RFC 6962, *Certificate Transparency*, for the domain-separation rationale
  in 7.3.
- [4] RFC 7493, *The I-JSON Message Format*.
- [5] FIPS 204, *Module-Lattice-Based Digital Signature Standard*.
- [6] Regulation (EU) 2024/1689 (Artificial Intelligence Act).
- [7] ISO/IEC Directives, Part 2, *Principles and rules for the structure and
  drafting of ISO and IEC documents*.
- [8] [NTI-1.md](../../NTI-1.md), the project specification.
- [9] [gap-analysis-24970-18229.md](gap-analysis-24970-18229.md), the boundary
  analysis against the two JTC 21 texts in approval.
