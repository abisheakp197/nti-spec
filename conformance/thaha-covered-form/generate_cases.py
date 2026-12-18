#!/usr/bin/env python3
"""Generate and reference-verify the Thaha AEE-Caller-Ref covered-form cases.

Scope: the HTTP Message Signature layer only.  Token validation, assurance
status, call_digest recomputation, receipt lookup, replay state and Linked
Verification are preconditions/out of scope; h and cd are opaque test-only
32-octet values here, not claims about a real receipt.

The five known Dictionary members are covered one by one with RFC 9421
Section 2.1.2 key selection.  That choice is deliberate: key-selected
values come from the parsed Dictionary, so member order and optional
whitespace do not change the signature base.  A whole-field ;sf value is a
different covered form and is not silently treated as equivalent.

Ed25519 is implemented from RFC 8032 arithmetic using only the Python
standard library, self-tested for sign/verify and
tamper rejection before any case is generated, and cross-checked against
OpenSSL during production (see README).
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CREATED = 1795000000
MEMBERS = ("es", "seq", "h", "txn", "cd")

# ---------------- Ed25519 (RFC 8032), standard library only ----------------
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _Q - 2, _Q) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)

def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q)
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q:
        x = x * _I % _Q
    if x % 2:
        x = _Q - x
    return x

_BY = 4 * pow(5, _Q - 2, _Q) % _Q
_B = (_xrecover(_BY), _BY)

def _edwards(p, q):
    x1, y1 = p; x2, y2 = q
    t = _D * x1 * x2 * y1 * y2 % _Q
    return ((x1 * y2 + x2 * y1) * pow(1 + t, _Q - 2, _Q) % _Q,
            (y1 * y2 + x1 * x2) * pow(1 - t, _Q - 2, _Q) % _Q)

def _scalarmult(p, e: int):
    if e == 0:
        return (0, 1)
    q = _scalarmult(p, e // 2)
    q = _edwards(q, q)
    return _edwards(q, p) if e & 1 else q

def _encode_point(p) -> bytes:
    x, y = p
    return (y | ((x & 1) << 255)).to_bytes(32, "little")

def _decode_point(data: bytes):
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    x = _xrecover(y)
    if x & 1 != (data[31] >> 7):
        x = _Q - x
    return (x, y)

def _hint(data: bytes) -> int:
    return int.from_bytes(hashlib.sha512(data).digest(), "little")

def ed25519_public(seed: bytes) -> bytes:
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8; a |= 1 << 254
    return _encode_point(_scalarmult(_B, a))

def ed25519_sign(seed: bytes, message: bytes) -> bytes:
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8; a |= 1 << 254
    pub = _encode_point(_scalarmult(_B, a))
    r = _hint(h[32:] + message) % _L
    r_enc = _encode_point(_scalarmult(_B, r))
    s = (r + _hint(r_enc + pub + message) * a) % _L
    return r_enc + s.to_bytes(32, "little")

def ed25519_verify(pub: bytes, message: bytes, sig: bytes) -> bool:
    if len(pub) != 32 or len(sig) != 64:
        return False
    r_enc, s = sig[:32], int.from_bytes(sig[32:], "little")
    if s >= _L:
        return False
    try:
        r, a = _decode_point(r_enc), _decode_point(pub)
    except Exception:
        return False
    k = _hint(r_enc + pub + message) % _L
    return _scalarmult(_B, s) == _edwards(r, _scalarmult(a, k))

def _self_test() -> None:
    seed = hashlib.sha256(b"wimse-covered-form:self-test").digest()
    pub = ed25519_public(seed)
    sig = ed25519_sign(seed, b"covered-form self test")
    assert ed25519_verify(pub, b"covered-form self test", sig)
    assert not ed25519_verify(pub, b"covered-form self tesu", sig)

# ---------------- Case material ----------------
SEED = hashlib.sha256(b"wimse-covered-form-v1:caller-ed25519").digest()
PUBLIC = ed25519_public(SEED)
H = hashlib.sha256(b"wimse-covered-form-v1:opaque-receipt-record-hash").digest()
CD = hashlib.sha256(b"wimse-covered-form-v1:opaque-call-digest").digest()

def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()

def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")

VALUES = {
    "es": '"urn:example:evidence:caller"',
    "seq": "42",
    "h": f":{b64(H)}:",
    "txn": '"txn-covered-0001"',
    "cd": f":{b64(CD)}:",
}
DERIVED = [('"@method"', "GET"), ('"@path"', "/orders/42"),
           ('"@query"', "?view=evidence")]
PARAMS = (f';created={CREATED};expires={CREATED + 300}'
          ';nonce="cf0102030405060708090a0b0c0d0e0f"'
          ';tag="wimse-workload-to-workload"'
          ';wimse-aud="wimse://svcb.example.com/orders"')

def member_id(name: str) -> str:
    return f'"aee-caller-ref";key="{name}"'

def field(order=MEMBERS, values=None, sep=", ") -> str:
    values = VALUES if values is None else values
    return sep.join(f"{name}={values[name]}" for name in order)

def signature_base(covered, values=None, overrides=None) -> str:
    values = VALUES if values is None else values
    overrides = overrides or {}
    lines = []
    for ident in covered:
        if ident in overrides:
            value = overrides[ident]
        elif ident.startswith('"aee-caller-ref"'):
            value = values[re.search(r'key="([^"]+)"', ident).group(1)]
        else:
            value = dict(DERIVED)[ident]
        lines.append(f"{ident}: {value}")
    lines.append(f'"@signature-params": ({" ".join(covered)}){PARAMS}')
    return "\n".join(lines)

ALL = [i for i, _ in DERIVED] + [member_id(m) for m in MEMBERS]
BARE = [i for i, _ in DERIVED]

def make_input(field_value, covered, signed_base, verifier_base):
    sig = ed25519_sign(SEED, signed_base.encode())
    params = f'({" ".join(covered)}){PARAMS}'
    return {
        "test_only": True,
        "algorithm": "Ed25519",
        "key": {
            "kty": "OKP", "crv": "Ed25519", "alg": "Ed25519",
            "kid": "covered-form-test-key", "x": b64url(PUBLIC),
            "d_test_only": b64url(SEED),
            "seed_derivation": "SHA-256 of the ASCII string wimse-covered-form-v1:caller-ed25519",
        },
        "request": {
            "method": "GET", "authority": "svcb.example.com",
            "path": "/orders/42", "query": "?view=evidence", "body": None,
            "headers": {
                "aee-caller-ref": field_value,
                "signature-input": f"sig1={params}",
                "signature": f"sig1=:{b64(sig)}:",
            },
        },
        "covered_components": covered,
        "signature_base_signed": signed_base,
        "signature_base_verifier_reconstructed": verifier_base,
        "signature_base64": b64(sig),
    }

PRE = {
    "verification_time_unix": CREATED + 60,
    "scope": ("HTTP Message Signature layer only: token validation, assurance, "
              "call_digest recomputation, receipt lookup, replay state and "
              "Linked Verification are assumed or out of scope"),
    "key_binding": "the test-only Ed25519 key in input.key is the authenticated caller key",
    "opaque_members": "h and cd are opaque 32-octet test values, not a real receipt hash or call_digest",
    "covered_form": "each known AEE-Caller-Ref member selected separately with the RFC 9421 key parameter",
}
REFS = ["draft-thaha-wimse-agent-evidence-binding-04 Section 6",
        "RFC 9421 Section 2.1.2", "RFC 9421 Section 2.5",
        "RFC 9421 Section 3.2"]

def case(cid, title, status, inp, mutation, expected, notes, refs=REFS, tentative=None):
    c = {"id": cid, "title": title, "corpus": "thaha-covered-form",
         "target_draft": "draft-thaha-wimse-agent-evidence-binding",
         "target_revision": "04", "spec_refs": refs, "status": status,
         "preconditions": dict(PRE), "input": inp, "mutation": mutation,
         "expected": expected, "notes": notes}
    if tentative:
        c["tentative_reason"] = tentative
    return c

def build_cases():
    base = signature_base(ALL)
    cases = []
    cases.append(case(
        "CF-001", "All five caller-reference members covered by key selection",
        "normative", make_input(field(), ALL, base, base), None,
        {"result": "accept"},
        "Positive family 1. Member values are the strict Item serializations "
        "from the parsed Dictionary, without the Dictionary keys."))
    reordered = field(("cd", "txn", "h", "seq", "es"), sep=",   ")
    cases.append(case(
        "CF-002", "Same Dictionary reserialised in a different member order",
        "normative", make_input(reordered, ALL, base, base), None,
        {"result": "accept"},
        "Positive family 2. Identical signature and base to CF-001: RFC 9421 "
        "Section 2.1.2 key selection reads the parsed Dictionary and allows "
        "parameterized keys in any order, so wire order and optional "
        "whitespace do not enter the base. This result must not be read as a "
        "claim about whole-field ;sf coverage, whose Dictionary "
        "serialization retains member order."))
    altered = dict(VALUES, seq="43")
    cases.append(case(
        "CF-003", "Covered seq member altered after signing",
        "normative",
        make_input(field(values=altered), ALL, base, signature_base(ALL, altered)),
        {"name": "seq-altered-after-signing",
         "description": "seq changes from 42 to 43 after signing; the Signature value and every other component are unchanged."},
        {"result": "reject", "stage": "signature", "reason_code": "signature_invalid"},
        "Negative family 1. The verifier reconstructs seq=43 from the parsed "
        "Dictionary, so the CF-001 signature no longer verifies."))
    bare = signature_base(BARE)
    cases.append(case(
        "CF-004", "Caller reference present but absent from the covered components",
        "tentative", make_input(field(), BARE, bare, bare),
        {"name": "caller-ref-uncovered",
         "description": "AEE-Caller-Ref is sent unchanged, but no aee-caller-ref component identifier appears in Signature-Input; the signature over the remaining components is cryptographically valid."},
        {"result": "reject", "stage": "coverage", "reason_code": "caller_ref_not_covered"},
        "Negative family 2, tentative by design. The signature itself "
        "verifies; only a coverage requirement can reject this message.",
        refs=["draft-thaha-wimse-agent-evidence-binding-04 Section 5",
              "draft-thaha-wimse-agent-evidence-binding-04 Section 6",
              "RFC 9421 Section 3.2.1", "RFC 9421 Section 7.2.1"],
        tentative=("The -04 text defines the field (Section 6) and admission "
                   "(Section 5) but does not yet require a signed request to "
                   "cover it. The authors accepted that point for the next "
                   "revision; what remains to resolve is the exact rule: "
                   "MUST or SHOULD, all present known members by key "
                   "selection versus the whole field, treatment of unknown "
                   "members (which Section 6 says are ignored), and whether "
                   "an absent optional cd changes the required set. Until "
                   "that text lands this case records the proposed profile, "
                   "not a -04 conformance failure.")))
    wrong = signature_base(ALL, overrides={member_id("h"): f"h={VALUES['h']}"})
    cases.append(case(
        "CF-005", "Signer includes the Dictionary key in a key-selected value",
        "normative", make_input(field(), ALL, wrong, base),
        {"name": "dictionary-key-in-component-value",
         "description": "The signer computed the h component as the byte-level Dictionary entry h=:...: instead of the member Item :...:; the wire field and all other components are unchanged."},
        {"result": "reject", "stage": "signature", "reason_code": "canonicalization_mismatch"},
        "Negative family 3. RFC 9421 Section 2.1.2 canonicalizes the "
        "member_value and its parameters, not including the Dictionary key "
        "itself. A signer that copies the wire entry and a verifier that "
        "reconstructs the parsed Item disagree with no malformed field "
        "anywhere: the silent representation-divergence class."))
    return {"corpus": "thaha-covered-form", "corpus_version": "1",
            "target_draft": "draft-thaha-wimse-agent-evidence-binding",
            "target_revision": "04", "cases": cases}

# ---------------- Reference verifier (ours; never independent) ----------------
_MEMBER_RE = re.compile(r'([a-z][a-z0-9_-]*)=("[^"]*"|:[A-Za-z0-9+/=]+:|-?\d+)')

def parse_dictionary(value: str) -> dict:
    return dict(_MEMBER_RE.findall(value))

def reference_judgment(c) -> tuple[str, str | None, str]:
    inp = c["input"]
    covered = inp["covered_components"]
    members = parse_dictionary(inp["request"]["headers"]["aee-caller-ref"])
    covered_keys = {re.search(r'key="([^"]+)"', i).group(1)
                    for i in covered if i.startswith('"aee-caller-ref"')}
    if set(members) & set(MEMBERS) - covered_keys:
        return "reject", "coverage", "known caller-reference member present but not covered"
    rebuilt = signature_base(covered, members)
    assert rebuilt == inp["signature_base_verifier_reconstructed"], c["id"]
    sig = base64.b64decode(inp["signature_base64"])
    if not ed25519_verify(PUBLIC, rebuilt.encode(), sig):
        return "reject", "signature", "Ed25519 verification failed over the reconstructed base"
    return "accept", None, ""

def main() -> int:
    _self_test()
    doc = build_cases()
    cases_path = HERE / "cases.json"
    cases_path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    results = []
    for c in doc["cases"]:
        observed, stage, message = reference_judgment(c)
        if c["status"] == "tentative":
            status = "review"
            message = (message + "; tentative: the -04 text does not yet "
                       "impose the coverage rule this case proposes")
        else:
            status = "pass" if observed == c["expected"]["result"] else "fail"
            if status == "pass":
                message = ""
        results.append({"case_id": c["id"], "status": status,
                        "observed": observed, "stage": stage, "message": message})
        print(c["id"], c["status"], "expected", c["expected"]["result"],
              "observed", observed, stage or "-", status)
    run = {
        "implementation": {"name": "covered-form reference verifier (generate_cases.py)",
                           "version_or_commit": "corpus-1", "url": None},
        "corpus": doc["corpus"], "corpus_version": doc["corpus_version"],
        "corpus_sha256": hashlib.sha256(cases_path.read_bytes()).hexdigest(),
        "target_draft": doc["target_draft"], "target_revision": "04",
        "run_at": "2026-12-10T20:35:00-05:00",
        "runner": {"kind": "reference",
                   "name": "Jiahui Miao covered-form reference run (not independent)"},
        "results": results,
        "environment": {"python": "3.12 standard library only",
                        "clock": f"fixed verification time {CREATED + 60} unix",
                        "scope": "signature layer only"},
    }
    out = HERE / "results" / "reference-run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n")
    print("wrote", cases_path.name, "and results/reference-run.json")
    print("corpus sha256", run["corpus_sha256"])
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
