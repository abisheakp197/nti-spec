# AEE-Caller-Ref covered-form cases — first cut

Author: Jiahui Miao. Target: `draft-thaha-wimse-agent-evidence-binding-04`,
Section 6 field definition, read first-hand 2026-12-10, with RFC 9421
Sections 2.1.2, 2.5, 3.2 and 3.2.1. Produced against the families promised
on the WIMSE list on 2026-12-09; not yet posted. Re-check against -05 when
it appears.

## The five cases

| ID | Standing | Family | Expected |
| --- | --- | --- | --- |
| CF-001 | normative | all five members covered by key selection | accept |
| CF-002 | normative | same Dictionary, different member order and optional whitespace | accept |
| CF-003 | normative | `seq` altered after signing | reject, signature |
| CF-004 | **tentative** | field present, absent from the covered components | reject, coverage |
| CF-005 | normative | signer includes the Dictionary key in a key-selected value | reject, signature |

Each case carries the full request, the base as signed, the base a verifier
reconstructs, test-only Ed25519 key material, one expectation, and — for
negatives — exactly one named fault.

## Two design decisions worth the authors' attention

1. **Key selection, not whole-field coverage.** The promised reorder
   positive is only true for RFC 9421 Section 2.1.2 `key` selection, where
   values come from the parsed Dictionary and parameterized keys may appear
   in any order. Whole-field `;sf` reserializes the Dictionary in member
   order, so the same reorder would change the base and fail. The corpus
   therefore covers `es`, `seq`, `h`, `txn`, `cd` one by one and says so in
   every case; if the next revision prefers whole-field coverage, CF-002's
   expectation flips and the corpus should be re-issued, not patched.
   Key selection also leaves unknown members unbound — Section 6 says they
   are ignored, so that is consistent, but the revision may want to say it
   out loud.
2. **CF-004 is tentative because -04 is silent.** Section 6 defines the
   field and Section 5 admits the call; neither yet requires a signed
   request to cover the caller reference. The message in CF-004 is
   cryptographically valid. It is recorded as the proposed profile with
   the unresolved questions named (MUST or SHOULD; key selection versus
   whole field; unknown members; the required set when `cd` is absent),
   and the matrix keeps it in `review`, outside every pass rate.

CF-005 is the representation-divergence case in miniature: no malformed
field anywhere, one side copies the wire entry `h=:...:`, the other
reconstructs the parsed Item `:...:` as Section 2.1.2 requires ("not
including the Dictionary key itself"), and the signatures simply disagree.

## Scope and honesty boundaries

- Signature layer only. Token validation, assurance status, `call_digest`
  recomputation under the companion document, receipt lookup, replay state
  and Linked Verification are preconditions, named in every case. `h` and
  `cd` are opaque 32-octet test values, not a real receipt hash or
  call_digest; an admission implementation must not expect them to match a
  recomputation.
- The signature parameters follow the WIMSE HTTP signature shape
  (created/expires/nonce/tag/wimse-aud, no keyid or alg), but no
  Workload-Identity-Token is carried: the test key is the authenticated
  caller key by precondition. This isolates the covered form; it is not a
  full admission conformance message.
- New corpus. Nothing here joins the 29 judged vectors of the signature
  set (DOI 10.5281/zenodo.25073165), and the reference row is ours, never
  an independent implementation. Independent external rows: 0 until a
  result file arrives.

## Recompute

```bash
python3 generate_cases.py            # regenerates cases.json + reference run
python3 ../../tools/case-gate/lint_cases.py cases.json
python3 ../../tools/case-gate/validate_run.py --cases cases.json \
    --run results/reference-run.json
python3 ../../tools/case-gate/build_matrix.py --cases cases.json \
    --runs results/reference-run.json \
    --out-json results/matrix.json --out-md results/matrix.md
```

Standard library only. Ed25519 is implemented from RFC 8032 arithmetic in
the generator, self-tested for sign/verify and tamper rejection, and was
cross-checked during production: OpenSSL 3.0.13 `pkeyutl -sign -rawin`
over the CF-001 signature base with the same test seed produced a signature
byte-identical to the case file. The seed is SHA-256 of a published ASCII
string; all key material is test-only.

First readings (2026-12-10): lint 5/5 (normative 4, optional 0, tentative
1); reference run pass 4, review 1, fail 0; matrix 5 cells, reference rows
1, author 0, independent external 0.
