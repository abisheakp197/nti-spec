# CEN Workshop Agreement — Proposal and Terms of Reference

**Proposed deliverable:** CEN Workshop Agreement (CWA)
**Working title:** AI Execution Provenance and Runtime Authorization Evidence — Cryptographic Action Receipts for Autonomous Agents
**Short title:** NTI Action Receipts (CWA)
**Proposer:** NTI / Open Agent Audit (specification project, `nti-spec`)
**Document version:** 0.1-draft, 2026-12-15
**Companion documents:** [Draft CWA specification](draft-cwa-specification.md), [Gap analysis against FprEN ISO/IEC 24970 and prEN 18229-3](gap-analysis-24970-18229.md)

## 1. Status of this document

This is a **proposal**, prepared by the proposer for its own review. It is not a
CEN document, it has not been submitted to CEN or to any CEN member, and nothing
in it carries the status of a Workshop proposal until a CEN member or the
CEN-CENELEC Management Centre (CCMC) has accepted it.

Three things follow, and they constrain everything below:

1. **No legal capacity yet.** The project has no signatory able to execute the
   agreements a Workshop requires before May 2027. Section 11 states what that
   blocks and what it does not.
2. **No designation claimed.** This document is not a harmonised standard, is
   not cited in the *Official Journal*, and confers no presumption of conformity
   with any Union harmonisation legislation. Section 10 says so in the terms a
   reader of the AI Act needs.
3. **No safety scope.** A CEN Workshop cannot deal with safety aspects. The
   scope in Section 5 is drafted around that limit rather than in spite of it.

## 2. Proposed title

**AI Execution Provenance and Runtime Authorization Evidence — Cryptographic
Action Receipts for Autonomous Agents**

The title names an artefact, not a technology. "Execution provenance" is what
the receipt establishes: that a specific attempt was evaluated, by whom, against
which authority state, over which observation window. "Runtime authorization
evidence" is what it is for: a decision that can be re-examined after the fact
without access to the system that made it.

A shorter form, *NTI Action Receipts*, is proposed for the Workshop's internal
documents and for the `nti.receipt.pq/4` media type the draft specification
already uses.

## 3. Proposer

The proposal comes from the NTI / Open Agent Audit specification project. Its
governance, membership and decision rules are public in
[GOVERNANCE.md](../../GOVERNANCE.md), and the current Technical Steering
Committee is named there. The project publishes a draft specification
([NTI-1.md](../../NTI-1.md)), a conformance suite ([conformance/](../../conformance/README.md)),
and a reference implementation on PyPI.

Two facts about the proposer matter for how this proposal should be read.

**The proposer is not a company.** It holds no legal personality of its own
today. A CEN Workshop requires a proposer and, separately, a Workshop
Secretariat drawn from a CEN member. Section 11 sets out the dependency.

**The receipt vocabulary is currently defined outside the specification.** The
`nti.receipt.pq/4` receipt format and its `nti.wimse.interop/1` profile are
specified in the project's interoperability work, not in NTI-1's normative text.
A CWA would give that vocabulary its first normative home in a European
deliverable. This is the strongest single argument for the proposal: the
artefact exists, is implemented, and has no standard to be wrong against.

## 4. Justification and market relevance

### 4.1 The problem the deliverable addresses

An AI system's record of what it did is usually written by the same party that
is being examined. A log line says *the system recorded that it allowed this*.
It does not say *the engine decided to allow this*, and the difference is the
whole of the audit question. Regulation (EU) 2024/1689 asks providers of
high-risk systems to keep automatically generated logs (Article 12), to retain
them (Article 19), and asks deployers to keep theirs for at least six months
(Article 26(6)). None of those articles says what makes a log entry evidence
rather than an assertion.

The gap is narrow and specific: **there is no European deliverable that
specifies a signed, offline-verifiable record binding an authorization verdict
to the observation that followed it.** A CWA is the right instrument for it,
because a CWA can be produced in months rather than years and can carry
requirements an implementer can test.

### 4.2 Market relevance

- **Procurement.** Buyers of agentic systems are starting to ask suppliers for
  execution evidence in tenders. Without a shared format, every buyer invents an
  acceptance test and every supplier answers a different questionnaire.
- **Conformity assessment.** Notified bodies and assessors need a checkable
  artefact to examine. A receipt that verifies offline, with no access to the
  deployer's systems, is examinable in a way a log export is not.
- **European scale.** Once a European standard is cited in the *Official
  Journal*, suppliers outside the Union adopt it to keep single-market access.
  That mechanism is why a European deliverable on this artefact is worth more
  than a vendor format, and it is the only reason to route the work through CEN
  rather than publish it as a project specification.
- **Open source as a stakeholder, not a bystander.** Most agent runtimes are
  built on open-source components. A requirement that only a large vendor can
  satisfy will be ignored by the majority of deployments.

## 5. Scope

### 5.1 In scope

1. **Receipt data model.** A normative field set for an action receipt,
   including the verdict, the authority state it was evaluated against, the
   receiver observation, and the observation window.
2. **Commitment structure.** How a set of receipts is committed to a Merkle root
   with domain separation, so that a record set can be checked against a root a
   third party holds.
3. **Verdict vocabulary and fail-closed behaviour.** Three outcomes — pass, fail,
   inconclusive — with the rule that absence of evidence never yields a pass.
4. **Receiver observation and zero-arrival rules.** What a signer may record
   about the receiver, and when non-arrival may and may not be concluded.
5. **Canonicalization.** One byte-level serialization for signed payloads, with
   duplicate-key refusal, number rules, and frozen time and digest forms, so
   that two implementations agree on what was signed.
6. **Conformance requirements.** Testable statements, and a shared test-vector
   set, so that a claim of conformance is checkable by a third party.

### 5.2 Out of scope

| Excluded | Why |
| --- | --- |
| Safety, including safety-related AI functions | A CEN Workshop cannot deal with safety aspects; this is a constraint of the instrument, not a preference of the proposer |
| Model quality, accuracy, robustness, bias | Covered by other JTC 21 and SC 42 work; a receipt records what happened, not whether the output was good |
| Conformity assessment procedures, notified-body operation, CE marking | The receipt is input to an assessment, never the assessment |
| Legal interpretation of the AI Act, or of any national law | The CWA is a technical document; Annex A maps obligations to artefacts and claims nothing about compliance |
| Certification schemes and marks | Stewardship and certification are separate; the project does not certify |
| Identity proofing, key custody, HSM profiles | Referenced, not specified |
| Transport protocols and wire formats for receipt exchange | Referenced where an existing protocol fits; not redefined |

### 5.3 Boundary statement

The CWA specifies **how to record and verify that an action was authorized and
what was observed**, in a form a third party can check offline. It does not
specify **whether an action should have been authorized**, and it does not
specify **whether a system is safe, lawful, or fit for purpose**. A reader who
wants the second and third things is looking for a different deliverable, and
this proposal should not be read as promising them.

## 6. Objectives and success criteria

The Workshop succeeds if, at publication, all of the following are true.

1. An implementer with no prior knowledge of the project can produce a
   conforming receipt from the specification alone, without reading a reference
   implementation.
2. Two independent implementations, in different languages, produce byte-identical
   canonical forms for the shared test-vector set.
3. A verifier returns the same verdict on the same receipt set across
   implementations, including on the negative cases, and never returns a pass on
   absent evidence.
4. The document is written so that a JTC 21 committee working on logging or
   oversight can cite it without having to reconcile it against its own text.
5. At least three independent organisations have contributed technically, so
   that the CWA is not a single-vendor artefact wearing a European cover.

Objective 5 is the one most likely to fail, and it should be tracked from the
first meeting rather than assessed at the end.

## 7. Relationship to existing work

### 7.1 The complementarity rule

Two JTC 21 deliverables are in approval, and both are frozen pending ballot:

- **FprEN ISO/IEC 24970** — final draft, approval stage (ISO stage 50).
- **prEN 18229-3** — draft, approval stage (ISO stage 50).

A text at stage 50 can be voted on but not edited. The Workshop must therefore
treat both as **closed**. The CWA will not restate their requirements, will not
propose amendments to them, and will not be drafted in a way that would require
either to change for the two to coexist. Where the CWA and a frozen text touch
the same subject, the CWA describes the additional artefact and states the
boundary explicitly.

This is not a formality. A CWA that appears to pre-empt a text in ballot invites
a national body to vote against the text, and the proposer would have caused
that. The gap analysis companion to this proposal
([gap-analysis-24970-18229.md](gap-analysis-24970-18229.md)) exists to make the
boundary auditable before, not after, submission.

### 7.2 What the CWA adds that a logging standard does not

A logging requirement says what must be recorded. A receipt says what must be
**signed, committed and re-derivable**. The additional properties are:

- the verdict is inside the signed payload, so a record cannot be constructed
  after the fact by a party that did not make the decision;
- the record set is committed to a Merkle root, so truncation is detectable
  against a root someone else holds;
- the receiver observation is inside the same signed payload, so the signer
  cannot alter what it claimed to observe;
- verification is offline, so the examiner does not depend on the examined
  party's infrastructure.

None of these is a substitute for a logging requirement. A system can satisfy a
receipt specification perfectly and still fail to log an action at all, because
receipts are emitted for evaluated actions and nothing in a receipt proves the
emitter evaluated every action.

### 7.3 Other bodies

| Body | Work | Relationship |
| --- | --- | --- |
| IETF WIMSE | Workload identity in multi-system environments; an interop profile carries an NTI receipt schema | The `nti.wimse.interop/1` profile is named for this alignment; the CWA would reference, not replace, WIMSE identity work |
| W3C | Agent protocol community work | Discussion venue for the draft, not a standards home for this artefact |
| ISO/IEC JTC 1/SC 42 | AI management systems (ISO/IEC 42001) and related | Organisational controls; a receipt is evidence an organisation's controls produced |
| CEN-CENELEC JTC 21 | European AI standardisation, including the two texts in approval | The committee this proposal is addressed to |

### 7.4 Status of the referenced designations

The designations `FprEN ISO/IEC 24970` and `prEN 18229-3` are used in this
packet as supplied by the proposer. **Their titles, scopes and clause structure
must be confirmed against the CEN and ISO catalogues before the Workshop
Description Form is submitted**, and the gap analysis expresses its comparisons
as requirement categories rather than clause numbers for exactly that reason.
A proposal that cites a standard's clause 7 from memory is a proposal that gets
returned.

## 8. Stakeholder categories

The Workshop is open to any interested party. The categories below are the ones
whose absence would make the deliverable wrong, so their participation is a
success criterion and not a courtesy.

| Category | What they bring | Why the deliverable fails without them |
| --- | --- | --- |
| AI providers and system integrators | Real emission paths, rate and latency constraints | A receipt format that cannot be emitted at production rate is not adopted |
| Deployers, including public administrations | What evidence is actually requested in procurement | Requirements written without a buyer are requirements nobody buys |
| Conformity assessment bodies and auditors | How evidence is examined, and what is rejected as self-asserted | The artefact exists to be examined; the examiner defines adequacy |
| SMEs and start-ups | Cost of implementation | A profile only a large vendor can meet is not a European standard |
| Open-source maintainers of agent runtimes | Implementability across languages | Cross-language byte agreement is the core requirement; it is unachievable without the implementers |
| National standards bodies | Mirror-committee review, and the route to national adoption | The CWA reaches national practice through them |
| Civil society, consumer and worker representatives | Effects on people subject to automated decisions | Evidence formats decide who can contest a decision |
| Academic and research organisations | Cryptographic review, and negative results | A commitment structure that has not been attacked is not yet a commitment structure |
| Data protection authorities and legal experts | Boundaries of what a record may contain | A receipt that becomes a personal-data repository is a liability |

## 9. Work plan and timeline

The plan is built around one hard date: the proposer can execute agreements from
**May 2027**, and not before. Everything that needs a signature sits after it;
everything that needs only work sits before it.

| Phase | Dates | Activity | Needs signature |
| --- | --- | --- | --- |
| 0. Packet preparation | Dec 2026 – Apr 2027 | Complete draft specification, gap analysis, test vectors, conformance harness; informal pre-consultation with candidate CEN members and with JTC 21 participants | No |
| 1. Proposer engagement | Feb 2027 – Apr 2027 | Identify a CEN member willing to act as Workshop Secretariat; agree editorial and cost arrangements | No, until terms are accepted |
| 2. Formal proposal | May 2027 | Submit Workshop proposal and Workshop Description Form (Parts A and B) to the CEN member, or to CCMC which assists in finding a member | Yes |
| 3. Description Form processing | Jun 2027 | CCMC allocates a project manager; form goes to JTC 21 and any other committee with overlapping scope for a 30-day consultation | Yes |
| 4. Announcement and kick-off | Jul 2027 | Workshop announced at least 30 days before the kick-off meeting; kick-off approves the final project plan and elects the editor | Yes |
| 5. Drafting | Jul 2027 – Oct 2027 | Comment resolution on the draft; two or more implementation reports against the test vectors | Yes |
| 6. Workshop approval | Nov 2027 | Workshop participants approve the final text | Yes |
| 7. Publication | Dec 2027 | CWA published; review date set | Yes |

Two scheduling notes.

**Phase 3 is where proposals stall.** A 30-day consultation that returns an
objection from a committee with overlapping scope sends the form to the CEN
Technical Board. The mitigation is Phase 0: talk to the JTC 21 participants
before the form exists, so that the first they hear of it is not a consultation
deadline.

**Phase 5 is where the technical risk sits.** Cross-language byte agreement is
the requirement most likely to be found unimplementable by a participant who
tries it. It is deliberately placed before approval rather than after
publication.

## 10. Deliverable and its status

The deliverable is a **CEN Workshop Agreement**. That means, precisely:

- it is developed by a Workshop, open to any interested party, and approved by
  the Workshop participants rather than by national ballot;
- it is not a European Standard (EN) and cannot become one by usage;
- it is not a harmonised standard, is not cited in the *Official Journal*, and
  **confers no presumption of conformity** with Regulation (EU) 2024/1689 or any
  other Union harmonisation legislation;
- it is reviewed on a cycle set at publication, and it is expected to be
  superseded by, or fed into, a formal standard if the subject matures.

The draft specification in this packet
([draft-cwa-specification.md](draft-cwa-specification.md)) is written in the
form a CWA takes, so that the Workshop starts from a text rather than a
template. It is a draft. The Workshop may replace every clause in it.

## 11. Resources, secretariat and the capacity constraint

### 11.1 What a Workshop requires

A CEN Workshop requires a **Workshop Secretariat drawn from a CEN member**. The
proposer cannot be its own secretariat. If the proposer approaches CCMC first,
CCMC assists in finding a member to take on the secretariat role. The
secretariat prepares the Workshop Description Form with the proposer and carries
the administrative work.

### 11.2 The capacity constraint, stated plainly

The project cannot execute a membership agreement, an IPR undertaking, or a
secretariat contract until May 2027. This blocks Phases 2 to 7 and does not
block Phases 0 and 1.

It is worth being explicit about what this proposal therefore is: **a complete
technical and procedural packet, held ready**, not a submission. The value of
preparing it now is that the eighteen months between a decision to standardise
and a published text are mostly drafting, and drafting needs no signature.

### 11.3 What the proposer brings

- A draft normative text with clause structure, testable requirements and an
  annex mapping to AI Act obligations.
- A conformance suite with a shared test-vector set, and two reference
  implementations in different languages that are checked against each other in
  continuous integration.
- A reference implementation published on PyPI.
- An editor willing to do the editorial work.

### 11.4 What the proposer needs

- A CEN member willing to act as Workshop Secretariat.
- Two or more organisations willing to implement and report, so that objective 5
  in Section 6 can be met.
- Review from a conformity assessment body, so that the requirements are the
  ones an assessor would actually test.

## 12. IPR and licensing

The NTI-1 specification, its conformance vectors and its normative
documentation are published under the **Community Specification License 1.0**
(see [LICENSE-SPEC](../../LICENSE-SPEC)). The reference implementation's source
code is Apache-2.0.

CEN deliverables carry CEN's own copyright and IPR regime, which is not the same
regime. The Workshop will need to agree, before drafting begins, how existing
CSL-licensed material is contributed into a CEN deliverable and what happens to
the CSL text afterwards. **This is an open item requiring legal review, and it
is listed here rather than discovered in Phase 4.** A proposer who has not
resolved it will be asked to resolve it under time pressure, which is the worst
time to resolve it.

Two commitments the proposer can make now:

1. Nothing in the CWA will require a royalty payment to implement.
2. The project will not use the CWA to obtain standing it does not have. The CWA
   is a document, not a certification programme, and the project's certification
   claims are separate from it and remain separate.

## 13. Risks

| Risk | Likelihood | Effect | Mitigation |
| --- | --- | --- | --- |
| No CEN member willing to take the secretariat | Medium | Proposal cannot proceed | Phase 1 starts four months before the submission date; approach several members in parallel |
| A JTC 21 committee objects during the 30-day consultation | Medium | Delay and possible CEN/BT referral | Pre-consultation in Phase 0; scope drafted to exclude safety and to avoid restating frozen texts |
| A frozen text changes during ballot | Low | Gap analysis becomes stale | The analysis is written in requirement categories, not clause numbers, and is re-checked before submission |
| Cross-language canonicalization found unimplementable | Medium | A core requirement is withdrawn in Phase 5 | Already tested in two languages in the project's CI before the Workshop starts |
| Single-vendor artefact in European clothing | High | The CWA is ignored, and correctly so | Objective 5 in Section 6; implementation reports required before approval |
| The receipt format is read as a compliance claim | High | Users over-rely on it, and a regulator rejects it | Status language repeated in the foreword, the scope, Annex A and Section 10 of this proposal |
| Proposer's capacity constraint slips past May 2027 | Low | Whole timeline moves | Phases 0 and 1 produce value regardless; nothing in them is wasted if the date slips |

## 14. Decision requested

From the reader of this proposal, one of three decisions:

1. **Proceed to Phase 1** — name a candidate CEN member to approach about the
   secretariat, and confirm that the scope in Section 5 is the scope worth
   proposing.
2. **Proceed with changes** — identify which of the excluded items in Section 5.2
   must be brought in, and accept the consequence that a Workshop may not be the
   right instrument if the answer is safety.
3. **Do not proceed** — in which case the packet remains a public specification,
   and the proposer should say so rather than continue to describe it as
   CEN-bound.

## 15. References

- CEN-CENELEC, <https://www.cencenelec.eu/> — the two European standardisation
  organisations and their members.
- CEN, *How to develop a CEN Workshop Agreement*, <https://boss.cen.eu/developingdeliverables/cwa/pages/default.aspx>
  — the process this timeline is built on: proposer reaches a CEN member or
  CCMC, a secretariat is required, a Workshop Description Form is prepared, and
  overlapping technical committees are consulted for 30 days.
- Regulation (EU) 2024/1689 (Artificial Intelligence Act),
  <https://eur-lex.europa.eu/eli/reg/2024/1689/oj> — Articles 12, 14, 15, 19, 26
  and 40.
- ISO, <https://www.iso.org/> — stage codes, including stage 50 (approval).
- IETF, <https://www.ietf.org/> — the WIMSE working group the interop profile is
  named for.
- W3C, <https://www.w3.org/> — the community group where the draft is discussed.
- [NTI-1.md](../../NTI-1.md) — the project specification this proposal builds on.
- [draft-cwa-specification.md](draft-cwa-specification.md) — the draft text.
- [gap-analysis-24970-18229.md](gap-analysis-24970-18229.md) — the boundary
  analysis against the two texts in approval.
