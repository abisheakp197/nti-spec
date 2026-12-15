# Gap Analysis — NTI Action Receipts against FprEN ISO/IEC 24970 and prEN 18229-3

**Companion to:** [CWA proposal and Terms of Reference](cwa-proposal-tor.md) and [Draft CWA specification](draft-cwa-specification.md)
**Version:** 0.1-draft, 2026-12-15
**Status:** for review before the Workshop Description Form is submitted

## 1. Read this first

This analysis compares the NTI receipt capability against the **expected**
logging and oversight requirements of two JTC 21 deliverables that are in
approval:

- **FprEN ISO/IEC 24970** — final draft, ISO stage 50.
- **prEN 18229-3** — draft, ISO stage 50.

**Neither text has been read in its published form for this analysis.** The
designations and their subject matter are taken from the proposer's working
notes. Before this document is used in a submission it shall be re-run against
the published texts, and every requirement identifier below shall be re-pointed
at the clause that actually contains it.

That is why the comparison is expressed in **requirement categories** rather
than clause numbers. A gap analysis that cites "clause 7.3" of a text nobody has
opened is worse than no analysis: it reads as diligence and functions as
invention. The categories below are the ones a logging or oversight standard in
this area is expected to contain; where the published text turns out to contain
something else, the category is replaced, not stretched.

Two rules govern the whole document.

1. **Both texts are closed.** A text at stage 50 can be voted on but not edited.
   Nothing here proposes an amendment to either, and nothing here should be read
   as a finding against either.
2. **Complementary means non-overlapping in requirement, not in subject.** Where
   a receipt touches a subject a frozen text also covers, the receipt shall be
   described as an additional artefact, and the boundary stated. Overlap in
   subject is acceptable; overlap in requirement is what invites an objection.

## 2. Method

For each requirement category the analysis records:

- **Expected requirement** — what the category asks of an implementer, stated in
  the neutral form a logging standard would use.
- **NTI artefact** — the field or rule in
  [draft-cwa-specification.md](draft-cwa-specification.md) that bears on it.
- **Coverage** — one of the five values in 2.1.
- **Boundary** — what the artefact does not establish, in the terms the frozen
  text would use.

### 2.1 Coverage values

| Value | Meaning |
| --- | --- |
| **Covered** | The receipt establishes the property, and a third party can check it offline |
| **Partial** | The receipt establishes part of the property; the remainder is an implementation or organisational obligation |
| **Not covered** | The receipt says nothing about the property |
| **Out of scope** | The property is outside the CWA's scope by design, and stating it is a boundary rather than a gap |
| **Conflict risk** | The receipt could be read as restating or contradicting a requirement of a frozen text; the CWA must be drafted to avoid this |

## 3. Summary

| Category group | Categories | Covered | Partial | Not covered | Out of scope | Conflict risk |
| --- | --- | --- | --- | --- | --- | --- |
| Logging and record-keeping (24970) | 8 | 3 | 3 | 1 | 1 | 2 |
| Oversight (18229-3) | 5 | 1 | 2 | 2 | 0 | 1 |
| **Total** | **13** | **4** | **5** | **3** | **1** | **3** |

Three of thirteen categories carry a conflict risk. That is the number that
matters for the proposal: each one is a place where a drafting choice decides
whether a national body reads the CWA as help or as interference.

## 4. Logging and record-keeping — expected requirements of FprEN ISO/IEC 24970

### 4.1 L-01 Event capture

**Expected requirement.** The system records events automatically over its
operational lifetime, without manual intervention, for the categories of event
the standard names.

**NTI artefact.** A receipt is produced by the same operation that produces the
verdict, so capture is not a separate step that can be forgotten at one call
site. See 6.1 and 8.2.

**Coverage.** Partial.

**Boundary.** A receipt is emitted for *evaluated* actions. Nothing in a receipt
proves the emitter evaluated every action, and nothing prevents an action that
bypasses the evaluation path. Event capture completeness is an implementation
property that a receipt set cannot establish on its own. An assessor who needs
completeness needs an anchor and a claim about the emission path, not more
receipts.

### 4.2 L-02 Minimum per-event fields

**Expected requirement.** Each record carries a defined minimum field set:
identification of the event, of the system, of the time, and of the outcome.

**NTI artefact.** The envelope in 6.2: `receipt_id`, `attempt_id`, `actor`,
`signer_id`, `decision`, `recorded_at`. Committed by `merkle_root`.

**Coverage.** Covered, for the fields it carries.

**Boundary.** The field set here is designed for authorization evidence, not for
general event logging. It carries no free-text description, no severity, and no
category taxonomy. An implementation that needs those adds them inside `action`,
where they are covered by the signature but not by this document's constraints.

### 4.3 L-03 Timestamping

**Expected requirement.** Records carry a time that is unambiguous, and the
ordering of records is recoverable.

**NTI artefact.** Frozen timestamp form in 10.6; `recorded_at`,
`observed_through` and `revoked_at` in 6.2 and 6.6.

**Coverage.** Covered.

**Boundary.** The frozen form fixes one spelling of an instant, which removes an
ambiguity a signature cannot tolerate. It does **not** establish that the
signer's clock is correct. A receipt whose `recorded_at` is wrong is internally
consistent and externally false, and only a trusted time source addresses that.

### 4.4 L-04 Record integrity and tamper-evidence

**Expected requirement.** Records are protected against alteration, and
alteration is detectable.

**NTI artefact.** ML-DSA-87 signature over the canonical envelope (10.9), and
the four-leaf commitment (Clause 7).

**Coverage.** Covered.

**Boundary.** Detects alteration by anyone who does not hold the signer key. It
does not detect alteration by the signer, which is a different problem: a signer
can sign a false receipt. The signature establishes who asserted, not whether
the assertion was true.

### 4.5 L-05 Completeness and truncation

**Expected requirement.** Records cannot be removed without detection, and the
completeness of a record set can be established.

**NTI artefact.** `merkle_root` and `log_id` (6.2 and 7.5), with the explicit
statement in 11.6 that a root alone proves nothing.

**Coverage.** Partial.

**Boundary.** A root proves what is in a set, never what is missing from it. A
record set with a receipt removed has a valid tree over the receipts that
remain. Completeness requires an anchor held elsewhere: a published head, a
length, or a witnessed root. This is the single most important boundary in the
document, and the one most likely to be misread as a guarantee.

### 4.6 L-06 Access, protection and retention

**Expected requirement.** Records are protected from unauthorised access, and
retained for a defined period.

**NTI artefact.** None.

**Coverage.** Not covered.

**Boundary.** Retention and access control are deployment and organisational
obligations. The receipt is designed to be verifiable offline, which means a
verifier needs no access to the record store; that is a property of the
verification model, not a retention policy. Article 19 and Article 26(6) of
Regulation (EU) 2024/1689 impose retention on providers and deployers; this
document imposes none.

### 4.7 L-07 System and version traceability

**Expected requirement.** A record can be tied to the system, and the version of
the system, that produced it.

**NTI artefact.** `signer_id` and `actor`, plus whatever the implementation
places inside `action`.

**Coverage.** Partial.

**Boundary.** `signer_id` identifies an operator, not a model, a build or a
deployment. An implementation that needs version traceability adds a version
field inside `action` or `authority`; this document does not require one, and
should not be read as providing it.

### 4.8 L-08 Human readability and export

**Expected requirement.** Records are exportable and intelligible to a human
reviewer or an authority.

**NTI artefact.** None.

**Coverage.** Out of scope.

**Boundary.** A receipt is a machine-verifiable artefact. A presentation layer
is a separate deliverable, and a CWA that tried to specify one would be
specifying a report format, which is not what the receipt is for.

### 4.9 Conflict risk in the 24970 group

| Category | Risk | Drafting response |
| --- | --- | --- |
| L-01 Event capture | A CWA that requires a receipt per action could be read as a stronger capture requirement than the frozen text's, and therefore as a competing requirement | State in the scope that a receipt does not establish capture completeness, and repeat it in the annex |
| L-05 Completeness | A CWA that presents `merkle_root` as a completeness mechanism would contradict the frozen text's treatment of record-set completeness | 11.6 states the limitation in the operative clause, not only in a note |
| L-02 Minimum fields | A field set that differs from the frozen text's minimum set could be read as an alternative minimum | Present the receipt fields as an *additional* set for authorization evidence, and map rather than replace |

## 5. Oversight — expected requirements of prEN 18229-3

### 5.1 O-01 Oversight capability

**Expected requirement.** A human overseer can understand the system's state and
intervene, including by stopping or reversing an action.

**NTI artefact.** A signed `decision` bound to the observation (6.4, 6.5), and
the authority state including `revoked_at` (6.6).

**Coverage.** Partial.

**Boundary.** A receipt records that a decision was made and bound. It does not
record that a human made it, and it does not provide an intervention mechanism.
The runtime halt and revocation state machine in
[NTI-1.md](../../NTI-1.md) §6 is the intervention mechanism; the receipt is the
evidence that it ran. A CWA should not claim the mechanism.

### 5.2 O-02 Oversight record

**Expected requirement.** Oversight activity is recorded, so that it can be
reviewed after the fact.

**NTI artefact.** `decision`, `receiver_observation.reason_code`, `revoked_at`,
and the three-way distinction in 9.2 between not attempted, unknown, and
revoked.

**Coverage.** Covered, for the decisions the signer evaluated.

**Boundary.** Records the decision, not the reviewer. An implementation that
needs reviewer attribution adds a reviewer identifier inside `decision`'s
enclosing object, where it is signed; this document does not define one, and a
receipt with no reviewer field shall not be described as evidence of human
review.

### 5.3 O-03 Escalation and stop

**Expected requirement.** There is a defined path from detection to stopping the
system, and the path is recorded.

**NTI artefact.** The `incomplete_check` and `resume_basis` vocabulary in
[NTI-1.md](../../NTI-1.md) §6.1–6.2 is the runtime side; a receipt records the
resulting `decision`.

**Coverage.** Not covered by this document.

**Boundary.** Escalation is a runtime and organisational process. This document
specifies the evidence a process leaves behind, not the process.

### 5.4 O-04 Overseer competence and authority

**Expected requirement.** The overseer has the competence, authority and
information to intervene.

**NTI artefact.** None.

**Coverage.** Not covered.

**Boundary.** This is an organisational requirement about people. A receipt
cannot bear on it, and a CWA that appeared to address it would be overreaching
into the frozen text's subject matter.

### 5.5 O-05 Transparency to the overseer

**Expected requirement.** The overseer can see what the system is doing in a form
they can act on.

**NTI artefact.** `receiver_observation` and the observation window
(`observed_through`, `submission_sealed`).

**Coverage.** Partial.

**Boundary.** Provides a verifiable record of what was observed. Does not provide
a live view, a dashboard, or an explanation of a model's reasoning.

### 5.6 Conflict risk in the 18229-3 group

| Category | Risk | Drafting response |
| --- | --- | --- |
| O-01 Oversight capability | A CWA describing a signed decision could be read as specifying an oversight capability, which is the frozen text's subject | Clause 11.8 and Annex A.2 both state that a receipt does not establish human oversight |
| O-02 Oversight record | If the frozen text defines an oversight record format, a receipt that also records oversight could be read as a competing format | The CWA should describe the receipt as an *authorization* record that an oversight record may cite, and should not call it an oversight record |

## 6. Where NTI does not replace either standard

This section is the one to read before drafting a submission. Each item is a
claim the CWA must not make.

| Claim the CWA must not make | Why not |
| --- | --- |
| "A receipt set satisfies the logging requirement" | Receipts are emitted for evaluated actions; completeness is an emitter property (4.1, 4.5) |
| "The Merkle root proves the log is complete" | A root proves what is in a set, not what is missing from it (4.5, 11.6) |
| "A signed decision is evidence of human oversight" | It is evidence that a decision was recorded and bound, not that a person made it (5.2, 11.8) |
| "The receipt establishes conformity with the AI Act" | Only a harmonised standard cited in the *Official Journal* confers a presumption of conformity (Annex A, Article 40) |
| "The receipt is a safety measure" | A CEN Workshop cannot deal with safety aspects, and a receipt secures evidence, not behaviour |
| "The receipt replaces a logging standard" | It is an additional artefact with a different property: signed, committed, re-derivable |

## 7. Questions for the JTC 21 secretariat before submission

These are the questions whose answers decide whether the scope in the Terms of
Reference is right. They are asked of the committee, not asserted by the
proposer.

1. Which clause of FprEN ISO/IEC 24970, if any, defines a minimum record field
   set, and does that clause describe the set as exhaustive?
2. Does either text define an artefact that is signed by the deciding component,
   as distinct from a record written by the system?
3. Does either text address the distinction between the time a revocation took
   effect and the time a check observed it?
4. Does either text address non-arrival, or the sealing of an observation
   window?
5. Is there an existing work item in JTC 21 or SC 42 on execution provenance, so
   that a CWA would duplicate rather than complement?
6. Would a CWA on an evidence artefact be read by the committee as within scope
   for JTC 21, or as belonging to another committee?
7. Which national bodies have mirror committees with an interest in this subject,
   so that Phase 0 consultation reaches them before the 30-day consultation?
8. Is there a review cycle or sunset date the committee would expect a CWA in
   this area to carry?

## 8. What would change this analysis

| Event | Effect |
| --- | --- |
| Either text is published | Every requirement identifier is re-pointed at a real clause, and the coverage values are re-derived |
| A text in ballot is amended before publication | The analysis is re-run; the categories are stable, the clauses are not |
| JTC 21 opens a work item on provenance | The CWA's justification changes from "no deliverable exists" to "a fast deliverable feeds the work item", which is a weaker but still valid argument |
| An objection is raised during the 30-day consultation | Section 6 becomes the negotiation document, and the scope narrows until the objection is answered |

## 9. References

- [cwa-proposal-tor.md](cwa-proposal-tor.md) — the proposal this analysis
  supports.
- [draft-cwa-specification.md](draft-cwa-specification.md) — clause numbers cited
  above refer to this draft, not to any published standard.
- [NTI-1.md](../../NTI-1.md) — §6 runtime halt and revocation, the intervention
  mechanism a receipt records the evidence of.
- [docs/compliance/eu-ai-act-art12-mapping.md](../compliance/eu-ai-act-art12-mapping.md)
  — the Article 12 mapping maintained separately from this packet.
