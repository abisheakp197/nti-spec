# EU AI Act Article 12 — Execution Evidence Mapping

**Status: draft (v1.0.0-draft), for critique.** This is an engineering mapping, not a legal
opinion, not an audit, and not a certification. NTI is not a harmonised standard. Article text
below is paraphrased; consult Regulation (EU) 2024/1689 for the authoritative wording.

**Scope.** The NTI `/4` receipt with profile `nti.wimse.interop/1`, verified by
`conformance/nti-receipts/verify_wimse_receipt.py` and `ube-foundation` 0.5.1.

**Dates.** Article 12 obligations apply to Annex III high-risk systems from 2 December 2027 and
to Annex I systems from 2 August 2028 (AI Omnibus Regulation, in force 27 July 2026).

## 1. Positioning against Article 40

Article 40(1) attaches a presumption of conformity only to harmonised standards whose references
are published in the *Official Journal*. NTI has no such status and claims none.

NTI is an **execution-provenance evidence layer**: it produces a signed record of what an AI
system did, bound to a specific attempt and observation window, which a provider or assessor may
cite as supporting evidence. It does not replace a harmonised standard, a conformity assessment
procedure, or any obligation of the provider or deployer.

## 2. Mapping

| Obligation | What the law requires (paraphrase) | NTI artefact | How a third party checks it | Limit |
| --- | --- | --- | --- | --- |
| **Art. 12(1)** | Technically allow automatic recording of events over the lifetime | `/4` receipt per evaluated action: `receipt_id`, `attempt_id`, `signer_id` | Signature verifies under ML-DSA-87; `merkle_root` recomputes | Proves recording occurred for actions that produced receipts; does not prove the emitter recorded every action |
| **Art. 12(2)(a)** | Identify situations that may present a risk (Art. 79(1)) or precede a substantial modification | `decision` object plus `receiver_observation.reason_code` | Decision and reason sit inside the signed payload | Risk classification itself belongs to the provider's Art. 9 system |
| **Art. 12(2)(b)** | Facilitate post-market monitoring (Art. 72) | `observed_through` window and `submission_sealed` | Verifier establishes whether the window is closed | NTI does not operate a monitoring process |
| **Art. 12(2)(c)** | Support monitoring under Art. 26(5) | `receiver_observation` bound to `attempt_id` | Observation is signed by `signer_id` and commits to the attempt | Deployer-side monitoring workflow is organisational |
| **Art. 12(3)(a)–(d)** | Minimum per-use fields: start/end time, reference database, input data, identity of verifiers | `action` payload hash, `attempt_id`, `arrivals`, `recorded_at` | Fields are committed by `merkle_root` (leaf domain `nti-s5-leaf-v1:`, node domain `nti-s5-node-v1:`) | Field content completeness is implementation-specific; mapping an identifier to a natural person is out of scope |
| **Art. 19 & 26(6)** | Provider and deployer retain logs at least six months | `merkle_root` + `log_id` + sealed window | Independent verification offline with `nti-conformance` and `ube-foundation` 0.5.1, without access to the deployer's systems | NTI does not enforce a retention schedule; it proves a sealed window existed at verification time |
| **Art. 14 & 26(2)** | Human oversight; ability to intervene | `decision` (Allow/Deny) bound with `receiver_observation`; `revoked_at` | Verifier returns `INCONCLUSIVE` when the window is unsealed, the root does not match, or the profile is unrecognised | Proves a decision was recorded and signed; does **not** prove a human actually reviewed it |

### Fail-closed behaviour

`verify_wimse_receipt.py` never returns `PASS` on absence of evidence. It returns `INCONCLUSIVE`
(exit 2) when:

- `profile` is not `nti.wimse.interop/1` — it refuses to fall back to base rules;
- the recomputed Merkle root does not match `merkle_root`;
- `arrivals == 0` and `submission_sealed` is not `true` — non-arrival is not established while
  the observation window is open.

`FAIL` (exit 1) is returned when zero arrivals are observed over a sealed submission. `PASS`
(exit 0) is returned when at least one arrival is observed.

## 3. What this proves / what it does not prove

| Proves | Does NOT prove |
| --- | --- |
| The receipt was signed by the principal named in `signer_id`, and the signature verifies under ML-DSA-87 (FIPS 204) | Legal conformity with the AI Act, or any presumption of conformity under Art. 40 |
| The audited record set matches the committed `merkle_root`, with leaf/node domain separation | That a human exercised oversight (Art. 14) — only that a decision was recorded and bound |
| The observation window is closed and sealed, or the verifier says `INCONCLUSIVE` | That every action was logged — emitter completeness is an implementation property |
| Authority state relative to the action, including `revoked_at` | Absence of unlogged side effects, or correctness of the model's output |
| Verification runs offline, without access to the deployer's systems | That `signer_id` maps to a natural or legal person |
| A sealed window existed when verification ran | That logs were retained for six months |

## 4. Independent verification to date

Every link below was fetched and checked while writing this document.

1. **IETF WIMSE PR #2** — NTI receipt schema for Section 7 harness alignment; merged
   2026-12-17, head `6493a01`, merge commit `796dfd0`.
   <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/2>
2. **AMEP interop mapping** — commit `430b945` in `stafordtituss/amep`:
   "interop/nti: Neutral Trust Infrastructure's four exchange receipts as AMEP evidence".
   <https://github.com/stafordtituss/amep/commit/430b945>
3. **Agentic Datacenter GREEN Agentic Seal, 2026-W50** — NTI TrustEngine, registration #89:
   6/6 weekly scenario runs passed; generator 2, beacon round 34599412, declared check: mandates.
   <https://github.com/agentic-datacenter/agentic-datacenter/blob/weekly-registry/seals/nti/2026-W50.json>
   The issuing project states that a seal is a weekly benchmark result and is *not* certification
   or independent reproduction (issue #267).
4. **PyPI `ube-foundation==0.5.1`** — wheels and sdist published; the release carries
   `SHA256SUMS.sigstore.json`; release digests match the PyPI digests.
   <https://pypi.org/project/ube-foundation/0.5.1/>
5. **NTI runtime-halt and resume vectors** — `vectors/public-test-vectors.json`, NTI-authored,
   derived from NTI-1 §6.1–6.2 and the transition-contract spec (Xinghua Zhao, 2026-10-30).
   The file states it is not AITB-Bench output.
6. **IETF WIMSE PR #5** — strict JCS, duplicate-key rejection, frozen forms, and the
   offline-signature/live-authority separation; CI green at `c1fea58`.
   <https://github.com/webMethodMan/wimse-delegation-interop-profile/pull/5>

## 5. Verifying in under two minutes

```bash
pip install --no-cache-dir ube-foundation==0.5.1
python conformance/nti-receipts/verify_wimse_receipt.py receipt.json --log log.json
# exit 0 = PASS, 1 = FAIL, 2 = INCONCLUSIVE, 3 = usage/IO error
```

## 6. References

- Regulation (EU) 2024/1689 (AI Act), Articles 12, 14, 19, 26, 40.
- AI Omnibus Regulation: in force 27 July 2026; Annex III high-risk from 2 December 2027,
  Annex I from 2 August 2028.
- `COMPLIANCE_CROSSWALK.md` — wider control mapping (Art. 12, SOC 2 CC6.1, ISO/IEC 42001).
- `NTI-1.md` §6.1–6.2 — fail-closed semantics and resume basis.
