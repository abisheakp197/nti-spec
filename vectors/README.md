# Published test vectors

Two machine-readable files and one checker. Both files are consumed by code in
this repository and by external harnesses, so their shape is a contract rather
than a convenience.

| File | What it is | Consumed by |
| --- | --- | --- |
| `public-test-vectors.json` | 21 runtime-halt, resume and retry vectors for the NTI-1 §6 state machine | Gate implementations; AITB presets that wrap a gate |
| `canonicalization-vectors.json` | 15 canonical forms, 8 refusals, 12 frozen fields | `conformance/jcs_parity.py`, and any implementation claiming JCS conformance |
| `validate_vectors.py` | Consistency check for both files | CI |

```console
$ python vectors/validate_vectors.py
ok  public-test-vectors.json: 21 cases, DENY=12, INCONCLUSIVE=5, PASS=4
ok  canonicalization-vectors.json: 15 canonical forms, 8 refusals, 12 frozen fields

vector files are internally consistent
```

The checker does not run the vectors. It checks that each file still says what
it claims: no verdict outside the enum, no duplicate id, no undeclared family,
no case missing a field, and an exit-code table that matches the vocabulary. A
consumer that reads the file by key fails silently when one of those drifts,
which is why it is checked rather than assumed.

## `public-test-vectors.json`

### Case shape

Every case carries `id`, `title`, `family`, `spec_ref`, `given`,
`expected_verdict`, `expected_state` and `rationale`. The top-level `schema`
block declares that list, the verdict enum, the exit codes and the families, so
a consumer does not have to infer any of it from the cases.

### `expected_verdict` semantics

The top-level `schema.expected_verdict` block is normative for this file:

| `expected_verdict` | Meaning | Exit code |
| --- | --- | --- |
| `PASS` | The condition required to proceed was established | 0 |
| `DENY` | The runtime must not proceed, and the reason is established. A finding, not an absence of one | 1 |
| `INCONCLUSIVE` | The condition could not be established, so the runtime must not proceed. Fail-closed | 2 |

`INCONCLUSIVE` is not a soft `DENY`. A `DENY` says what is wrong; an
`INCONCLUSIVE` says what is unknown. Collapsing them is how an unreachable
registry becomes an approved action.

### Why the exit-1 slot has two names

These are runtime-gate vectors, so the exit-1 verdict is `DENY`. The receipt
verifier in the WIMSE interop projection answers a different question — was
arrival established — and names the same exit-1 slot `FAIL`.

| Vocabulary | Values | Exit codes | Answers |
| --- | --- | --- | --- |
| Runtime gate | `PASS`, `DENY`, `INCONCLUSIVE` | 0, 1, 2 | May this action proceed? |
| Receipt verifier | `PASS`, `FAIL`, `INCONCLUSIVE` | 0, 1, 2 | Is this receipt sound evidence of arrival? |

They share exit codes and `INCONCLUSIVE` semantics. They do not share the middle
name, because a gate `DENY` and a verifier `FAIL` are findings about different
questions, and a document that reports one as the other is reporting something
the component did not produce. `schema.expected_verdict.alias` records the
mapping for consumers that need it.

### Families

`halt`, `pause`, `resume`, `reverify`, `rollback`, `retry`.

The `retry` family covers mid-task halt and retry-reissue: a retry is a new
attempt with a new `attempt_id`, sharing the capability token is normal, reusing
the `attempt_id` or the `receipt_id` of a settled attempt is a replay claim, and
a retry while the prior attempt is still in flight is `INCONCLUSIVE` because the
side that is retrying cannot establish whether the first attempt will land.

### Provenance and limits

These are NTI-authored vectors written against the specification, not output
from any harness. Passing them shows that an implementation agrees with the
vectors. It does not show that the implementation is correct on cases nobody
wrote down, and it is not a conformance verdict from any body.

## `canonicalization-vectors.json`

Three sections:

- `canonicalize` — input text, expected canonical text, and a `profile` field.
  Cases marked `"profile": "jcs"` are pure RFC 8785 number formatting; the
  strict profile used for signed payloads refuses non-integral numbers, so those
  cases are checked on the non-strict path to keep the formatter itself tested.
- `reject` — input text plus the machine-readable `reason` a strict
  implementation must produce. A case that is accepted is a failure.
- `frozen` — timestamp, digest and decimal forms, each with an `ok` boolean.
  This is where "render once, sign those bytes" is made testable: one instant has
  several spellings and a signature admits one.

`conformance/jcs_parity.py` runs the file through a Python and an ECMAScript
implementation and compares case by case. A missing Node runtime is reported as
a skip, not a pass.

## Attaching to AITB

AITB (Assurance Instrument Test Bench) does **not** consume a vectors file.
`docs/ATTACH-YOUR-INSTRUMENT.md` in `AITB-Bench/aitb-bench` asks for one command
with two invocations: a case that must pass (exit 0 plus a marker line) and a
case that must turn red (exit non-zero, declared `expect_status: FAIL`). A green
that has never been seen red is not treated as green.

So there is nothing to place at a repo root and no file name to match. The
attachment for the receipt verifier is a preset with two `cmd` lines:

```json
{"id": "nti.good-case-passes", "type": "cmd",
 "cmd": "python <path>/conformance/aitb/nti_instrument.py --fixture good",
 "expect": "INSTRUMENT: PASS"},
{"id": "nti.known-defect-turns-red", "type": "cmd",
 "cmd": "python <path>/conformance/aitb/nti_instrument.py --fixture bad",
 "expect_status": "FAIL"}
```

That instrument lives in the profile repository, next to the verifier, the
pinned key and the signed receipts:
`conformance/aitb/nti_instrument.py` and `conformance/aitb/nti-instrument.json`
in `abisheakp197/wimse-delegation-interop-profile`. Its negative control is
generated at run time — the pinned receipt with `arrivals` flipped and the
signature untouched — so no tampered artifact is committed anywhere.

Two consequences worth stating plainly:

- **`vectors/` here is not an AITB attachment point.** AITB's own `vectors/`
  directory holds its negative corpus for its own instrument. Naming a file
  after it would not make AITB read it.
- **The preset's paths need one edit.** AITB runs a `cmd` check from
  `aitb_bench/`, so the two lines must point at wherever the profile repository
  is cloned. Editing them is the documented attachment step, not a workaround.
