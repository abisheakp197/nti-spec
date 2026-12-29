# Revision 2 — status, corrections and open questions

Status: proposal. Nothing here has been ratified, and nothing here changes a
published revision-1 vector, Merkle recipe, signature algorithm or authorization
semantic. The implementation-side companion, with the tests that back each claim,
is `docs/nti-spec-revision-2-plan.md` in
[Neutral-Trust-Infrastructure](https://github.com/abisheakp197/Neutral-Trust-Infrastructure).

## 1. Where revision 1 stands

Revision 1 is frozen as an artifact set: receipts under `nti.receipt.pq/3` … `/7`,
the WIMSE projections at four, five and six slots, and the report vocabulary —
overall `PASS`/`FAIL`/`INCONCLUSIVE` with exit 0/1/2, layer state including
`NOT EVALUATED` and now `NOT APPLICABLE`, reason codes `NOT_EVALUABLE` and
`STALE`. A verifier dispatches on the profile a receipt names and refuses to
check one recipe under another's rules.

## 2. Three corrections carried into the note

1. **An unasked layer is not a pass.** A receipt that poses no status question
   reported `PASS` on the authority layer with `authority_applicable: false`. It
   now reports `NOT APPLICABLE`, which ranks with `PASS` when layers combine, so
   no overall verdict or exit code changes. `NOT EVALUATED` keeps its own meaning:
   the question was put off because an earlier layer refused the document.
2. **Provenance is named.** The report carries `authority_evidence`:
   `issuer_account` (the receipt's own root-bound status fields), `status_source`
   (a supplied `nti.status-response/1` that verified and bound to the receipt),
   `unverified_status_source`, `absent`, or `null`. A `PASS` over
   `issuer_account` is unedited and consistent and is still the issuer's account
   of what the source said.
3. **The requirement is the receiver's.** Requiring the status source's signature
   stays opt-in for revision 2 — `--require-status-evidence` at the verifier, or
   `status_evidence.require_source_signature` in `nti.receiver.policy/1`. Making
   it the default would move every published base-receipt `PASS` to
   `INCONCLUSIVE` without any bytes changing.

## 3. Open design questions

1. Does revision 2 define a profile in which the status source's signature is
   mandatory, and what does a base receipt do under it?
2. Is `NOT APPLICABLE` accepted as a layer word alongside `NOT EVALUATED`?
3. Should the six status-information states (none, referenced, present-present,
   present-absent, stripped-recoverable, stripped-unsupported) become a report
   field, or stay inferable from the flags and findings?
4. What does a stripped receipt claim? Until this is answered, selective
   disclosure stays unimplemented rather than guessed at.
5. Is `authority_evidence` the right name and granularity, or should the
   specification define the four values itself?

## 4. What is not in this revision

Selective disclosure, receipt refresh after signing, hardware key custody, and any
claim of certification, approval or adoption. Each is absent on purpose and said
so in the implementation's `docs/implementation-status-revision-1.md`.
