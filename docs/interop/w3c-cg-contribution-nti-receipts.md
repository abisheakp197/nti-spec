# Cryptographic Execution-Provenance Receipts for AI Agents (NTI Layer)

- **Contribution to:** W3C AI Agent Protocol Community Group (<https://www.w3.org/community/agentprotocol/>)
- **Version:** 1.0.0-draft · 15 December 2026
- **Status:** Community Group contribution for discussion. The author participates
  in the Community Group as a participant. This is not a W3C deliverable, is not on
  the Recommendation Track, and implies no W3C or Member endorsement.

SHALL and SHOULD are used as defined in RFC 2119; SHALL is equivalent to MUST.

## 1. Problem

Delegation profiles establish who may act. They do not produce a record that a
specific action was executed and observed, in a form that survives leaving the
operator's systems. An agent's transcript is self-asserted, operational logs are
local and mutable, and a verifier without access to the deployer cannot tell "no
arrival was observed" from "no arrival had been observed yet" — a distinction that
decides whether an action happened at all.

Deployers that must produce evidence to a third party already need the artefact
this gap omits: a record that can be checked after it has left the deployer's
control.

## 2. Proposal and scope

Define a signed execution-provenance receipt: one per evaluated action, committing
to four things — the action requested, the decision taken, what the receiver
observed, and the receipt's identity and issue time — bound under a fixed Merkle
root and signed with a post-quantum signature scheme.

- A receipt SHALL commit to those four items and to nothing outside them.
- A verifier SHALL refuse a receipt it cannot check rather than infer a verdict
  from partial evidence.
- A receipt SHOULD verify offline, without a revocation registry and without the
  deployer's systems.

In scope: data model, canonicalization, verdict semantics, observation binding.
Out of scope: delegation issuance, policy languages, transport, registry
operation, conformity assessment. This proposes an evidence object, not a control.

## 3. Relation to WIMSE, WAG and AIMS

- **WIMSE** (`draft-ezell-wimse-delegation-interop-profile`): complementary. That
  profile governs the exercise of authority; this receipt records the result. It
  can be referenced as the evidence object without changing the profile's state
  machine.
- **WAG (agent gateway):** the natural receiver. It sits on the path, observes
  arrivals, and holds the vantage point that separates a sealed window from an open
  one, so it is the natural emitter.
- **AIMS (ISO/IEC 42001):** the receipt is evidence fed into a management system,
  not a control inside it. It does not evidence that a control was operated.

## 4. Receipt data model

`format` is `nti.receipt.pq/4`; `profile` is `nti.wimse.interop/1`. A verifier
SHALL dispatch on `profile`, SHALL NOT infer it from field names, and SHALL refuse
an unrecognised profile rather than fall back to base-format rules.

| Leaf | Payload |
| --- | --- |
| 1 | the `action` object, carrying the payload by digest rather than by inclusion |
| 2 | `{"decision": decision}` |
| 3 | the `receiver_observation` object |
| 4 | `{"receipt_id": …, "issued_at": …}` |

`merkle_root` is `N(N(L1, L2), N(L3, L4))` with distinct leaf and node prefixes.
`issued_at` SHALL be read from the envelope, not defaulted: a defaulted field makes
an absent value and an explicit null produce the same leaf.

## 5. Canonicalization

RFC 8785, with four restrictions — each a place where language defaults disagree.
Duplicate object keys SHALL be refused at parse time, not resolved to the last
value. Integer literals SHALL be within the IEEE-754 safe range. Non-integral
numbers SHALL NOT appear in a signed payload, and a decimal amount SHALL be a
string. Object keys SHALL be sorted by UTF-16 code unit. Timestamps and digests
have frozen renderings, because a signer renders a value once and signs those
bytes. A verifier SHOULD report the digest of the exact bytes it verified, so a
disputed receipt can be diagnosed without guessing which parser produced it.

## 6. Fail-closed verdicts

| Verdict | Exit | Meaning |
| --- | --- | --- |
| PASS | 0 | The condition required to proceed was established |
| FAIL | 1 | The condition was established to be absent. A finding, not an absence of one |
| INCONCLUSIVE | 2 | Not established, so the runtime must not proceed |

INCONCLUSIVE SHALL NOT be reported as FAIL, and SHALL NOT be reported as PASS on
grounds that no contrary evidence was found.

A check that was never put to its question -- because an earlier check refused the
document -- SHALL be reported as `NOT EVALUATED`. That is a per-check state and
SHALL NOT become a fourth overall verdict.

An INCONCLUSIVE SHOULD carry a reason code: `NOT_EVALUABLE` when the evidence
needed to ask is absent or could not be bound to the receipt, and `STALE` when it
was read and does not describe the instant asked about. The codes refine
INCONCLUSIVE; they SHALL NOT be used to convert a FAIL into an INCONCLUSIVE or an
INCONCLUSIVE into a PASS. A FAIL MAY carry a code when a check above the refusing
one was never put to its question, and a reader SHALL decide from the verdict
first, so that a code cannot soften a FAIL.

## 7. Zero-arrival semantics (Cases A and B)

Same receiver, same log, same attempt, both carrying `decision: "Allow"`:

- **Case A** — zero arrivals, window still open at 10 s → INCONCLUSIVE, exit 2.
- **Case B** — zero arrivals, submission sealed → FAIL, exit 1.

A receipt can carry `Allow` and still fail the arrival question. A verifier SHALL
report the decision and the arrival verdict separately, SHALL NOT rewrite the
recorded decision, and SHALL state that it establishes arrival only — not that the
action was permitted.

## 8. What the receipt evidences

| Obligation class | What the receipt evidences | Limit |
| --- | --- | --- |
| Record-keeping | A signed record per evaluated action, bound to attempt and window | Does not evidence that every action produced a receipt |
| Human oversight | A decision was recorded, signed and bound to the observation | Does not evidence that a human reviewed it |
| Accuracy, robustness, cybersecurity | Integrity and authenticity of the record | Says nothing about model accuracy |
| Retention | A sealed window existed and verifies offline | Does not enforce a retention schedule |
| Deployer monitoring | Deployer-side observation, sealed and checkable | Does not evidence the monitoring process |

An engineering mapping, not a legal opinion. It confers no presumption of
conformity and is not a standard.

## 9. Security and post-quantum considerations

Signatures are ML-DSA-87 (FIPS 204). The rationale is retention: execution evidence
kept for years outlives classical signature security. Merkle leaves and nodes are
domain-separated, so a node digest cannot be passed off as a leaf digest. Offline
validity is not live authority — a verifier holds no registry and no agreed clock,
so it reports `revoked_at` as an observation and does not adjudicate it.

## 10. Independent verification

Links verified while writing this contribution:

- WIMSE PR #2, merged (`nti-wimse-receipts-v1`, head `6493a01`, merge commit
  `796dfd0`):
  <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/2>
- WIMSE PR #5, strict canonicalization and authority separation, CI green at
  `c1fea58`: <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/5>
- AMEP interoperability, `stafordtituss/amep` PR #151:
  <https://github.com/stafordtituss/amep/pull/151>
- Agentic Datacenter GREEN seal, 2026-W50:
  <https://github.com/agentic-datacenter/agentic-datacenter/blob/weekly-registry/seals/nti/2026-W50.json>
- `ube-foundation` 0.5.1:
  <https://pypi.org/project/ube-foundation/0.5.1/>
- Public test vectors:
  <https://github.com/abisheakp197/nti-spec/blob/main/vectors/public-test-vectors.json>

Reviews were also provided by Mikhail (four Merkle roots and ML-DSA-87 signatures
reproduced independently), Xinghua Zhao (transition-contract vectors) and Aunatron
(8thGuard, cross-language canonicalization). Those are cited by name; they are not
yet public documents.

## 11. Request to the group

Should this be incubated here, in the Agent Trust Protocol Community Group (whose
mission covers agent identity, trust and privacy), or in a dedicated task force?
No endorsement is requested. The contribution is offered as a starting text, and
the author will fold it into whichever group or track prefers to carry it.

Comments are welcome as issues at
<https://github.com/w3c-cg/ai-agent-protocol/issues/new> or on the group mailing
list, <https://lists.w3.org/Archives/Public/public-agentprotocol/>.
