# Independent verification of the covered-form cases against -05

Run 2026-12-18. Corpus `thaha-covered-form` v1, authored by Jiahui Miao against
`draft-thaha-wimse-agent-evidence-binding-04`. Re-checked here against **-05**
(13 December 2026).

## What changed between -04 and -05

-05 Section 6.1 now states the rule the -04 corpus recorded as tentative:

> When the request is signed ... the signature MUST cover each of the members
> above that is present, using the key parameter of Section 2.1.2 of [RFC9421]
> for the Dictionary member ... The members that are present are the required
> set: cd is covered when it is present and is not required when it is absent.
> A verifier MUST reject a signed request in which a known member is present and
> not covered. Unknown members are not covered and are not bound by the
> signature. The signature base is built from the parsed value, not from the
> bytes of the field.

So CF-004 moves from *tentative* to *normative*. Its expected result does not
change; its standing does. Re-issued against -05 the corpus should set
`target_revision: "05"` and `status: "normative"` for CF-004.

## Verifier

`verify_covered_form.py` is written from the -05 text and RFC 9421, not from
`generate_cases.py`. It parses `AEE-Caller-Ref` as an RFC 9651 Dictionary,
rebuilds the base from the parsed members (RFC 9421 Section 2.1.2, strict Item
serialization, dictionary key excluded), verifies Ed25519 with `cryptography`,
then applies the -05 coverage rule.

```bash
pip install -r ../../requirements-ci.txt
python3 verify_covered_form.py cases.json
python3 probe_rules.py cases.json
```

## Results

| Case | -05 expected | Independent result | Verdict | Reason |
| --- | --- | --- | --- | --- |
| CF-001 | accept | accept | match | Base reconstructed from parsed members is byte-identical to the signed base |
| CF-002 | accept | accept | match | Same base as CF-001 despite reordered members and padding whitespace |
| CF-003 | reject (signature) | reject (signature) | match | `seq` reconstructs to 43; signature was over 42 |
| CF-004 | reject (coverage) | reject (coverage) | match | Signature valid; five present known members, none covered |
| CF-005 | reject (signature) | reject (signature) | match | Signer included the Dictionary key; reconstructed `h` line differs |

Test key material checked: `SHA-256("wimse-covered-form-v1:caller-ed25519")`
equals `d_test_only`, and the public key derived from that seed equals `x`.

## Probes of the sentences around the cases

| Probe | Rule | Result |
| --- | --- | --- |
| P1 unknown member present, not covered | unknown members ignored and unbound | accept |
| P2 `cd` absent, other four covered | `cd` optional | accept |
| P3 one known member dropped from coverage | present known member not covered MUST reject | reject (coverage) |
| P4 whole-field `;sf` coverage only | Section 6.1 names the key parameter | reject (coverage) |
| P5 one-bit signature flip | verifier negative control | reject (signature) |

P4 is the one open question: a signature over the whole field with `;sf` covers
every member in substance, but it does not use the key parameter that Section
6.1 names, so a literal verifier rejects it. If `;sf` coverage is meant to be
acceptable, the text needs a sentence saying so.

## Merkle vector cross-check

`nti-conformance` 0.3.0 on PyPI verifies ML-DSA-87 receipts and has no RFC 9421
path, so it does not apply to the covered-form layer. It was used for the receipt
side instead.

The root was recomputed from the receipt's own fields, using the recipe in
`docs/cen/draft-cwa-specification.md`:

```text
inner_i = sha256(canonical(payload_i))
leaf_i  = sha256("nti-s5-leaf-v1:" || inner_i)
node    = sha256("nti-s5-node-v1:" || left || right)
```

| Receipt | Recomputed root | Stored root |
| --- | --- | --- |
| `WIMSE-EX-01-execution-observed` | `cebc7f7b646f281470395ddb9389a6f402e47beb8240fee239e1640020acaea4` | same |

`nti-conformance` 0.3.0 also refuses that receipt as `INCONCLUSIVE`, "receipt is
missing observed_status": it predates `profile: nti.wimse.interop/1` and reads
the receipt as a base `/4` document. The refusal is correct fail-closed
behaviour, but the published tool needs the profile dispatch before it can check
the interop receipts.

## Provenance of these files

`README.md`, `cases.json` and `generate_cases.py` in this directory are Jiahui
Miao's corpus. They arrived in the repository root, where `README.md` replaced
the project README; the project README was restored and the corpus moved here.
The only edit to the corpus text is the padding of one table separator row, which
the repository's markdownlint requires; no prose, case or expectation changed.
`verify_covered_form.py`, `probe_rules.py` and this file are the independent run.
