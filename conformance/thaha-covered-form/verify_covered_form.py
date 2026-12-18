#!/usr/bin/env python3
"""Independent verifier for the Thaha AEE-Caller-Ref covered-form cases.

Written against the draft text and RFC 9421, not against the corpus generator.
Rules implemented, from draft-thaha-wimse-agent-evidence-binding-05 Section 6.1:

  * AEE-Caller-Ref is an RFC 9651 Dictionary.
  * The signature MUST cover each present known member (es, seq, h, txn, cd)
    using the RFC 9421 Section 2.1.2 `key` parameter.
  * A verifier MUST reject a signed request in which a known member is present
    and not covered.
  * Unknown members are ignored and unbound. cd is optional.
  * The signature base is built from the parsed value, not from wire bytes.

Usage: python3 verify_covered_form.py cases.json
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

KNOWN = ("es", "seq", "h", "txn", "cd")
FIELD = "aee-caller-ref"


# ---------------------------------------------------------------- RFC 8941
def _parse_string(s, i):
    assert s[i] == '"'
    i += 1
    out = []
    while i < len(s):
        c = s[i]
        if c == "\\":
            i += 1
            if i >= len(s):
                raise ValueError("dangling escape")
            out.append(s[i])
            i += 1
        elif c == '"':
            return ("string", "".join(out)), i + 1
        else:
            out.append(c)
            i += 1
    raise ValueError("unterminated string")


def _parse_number(s, i):
    j = i
    while j < len(s) and (s[j].isdigit() or s[j] in ".+-"):
        j += 1
    text = s[i:j]
    if "." in text:
        return ("decimal", text), j
    return ("integer", int(text)), j


def _parse_item(s, i):
    while i < len(s) and s[i] in " \t":
        i += 1
    if i >= len(s):
        raise ValueError("truncated item")
    c = s[i]
    if c == '"':
        value, i = _parse_string(s, i)
    elif c == ":":
        j = s.index(":", i + 1)
        raw = s[i + 1 : j]
        value, i = ("bytes", base64.b64decode(raw)), j + 1
    elif c in "?01":
        value, i = ("boolean", s[i + 1] == "1"), i + 2
    elif c.isdigit() or c in "-+":
        value, i = _parse_number(s, i)
    else:
        j = i
        while j < len(s) and (s[j].isalnum() or s[j] in "!#$%&'*+-.^_`|~:/"):
            j += 1
        value, i = ("token", s[i:j]), j
    # Parameters are parsed and discarded: RFC 9421 Section 2.1.2 excludes them
    # from the component value.
    while i < len(s) and s[i] == ";":
        i += 1
        while i < len(s) and (s[i].isalnum() or s[i] in "_-.*"):
            i += 1
        if i < len(s) and s[i] == "=":
            _, i = _parse_item(s, i + 1)
    return value, i


def parse_dictionary(text):
    members, i = {}, 0
    while i < len(text):
        while i < len(text) and text[i] in " \t,":
            i += 1
        if i >= len(text):
            break
        j = i
        while j < len(text) and (text[j].isalnum() or text[j] in "_-.*"):
            j += 1
        if j == i:
            raise ValueError(f"bad member key at {i}")
        key, i = text[i:j], j
        while i < len(text) and text[i] in " \t":
            i += 1
        if i >= len(text) or text[i] != "=":
            raise ValueError(f"expected '=' after {key}")
        value, i = _parse_item(text, i + 1)
        if key in members:
            raise ValueError(f"duplicate member {key}")
        members[key] = value
    return members


def serialize_dictionary(members):
    """RFC 8941 Section 4.1.2, members in wire order."""
    return ", ".join(f"{k}={serialize_item(v)}" for k, v in members.items())


def serialize_item(value):
    kind, v = value
    if kind == "string":
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if kind == "integer":
        return str(v)
    if kind == "bytes":
        return ":" + base64.b64encode(v).decode() + ":"
    if kind == "boolean":
        return "?1" if v else "?0"
    return v


# ---------------------------------------------------------------- RFC 9421
def split_inner_list(sigparams):
    assert sigparams.startswith("(")
    items, buf, i, in_q, esc = [], "", 1, False, False
    while i < len(sigparams):
        c = sigparams[i]
        if in_q:
            buf += c
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_q = False
        elif c == '"':
            in_q = True
            buf += c
        elif c == ")":
            if buf.strip():
                items.append(buf.strip())
            return items
        elif c == " ":
            if buf.strip():
                items.append(buf.strip())
            buf = ""
        else:
            buf += c
        i += 1
    raise ValueError("unterminated inner list")


def component_name(component):
    if not component.startswith('"'):
        raise ValueError(f"bad component {component!r}")
    end = component.index('"', 1)
    name = component[1:end]
    key = None
    rest = component[end + 1 :]
    if rest.startswith(";key="):
        raw = rest[len(";key=") :]
        key = raw.strip('"')
    return name, key


def build_base(case):
    req = case["input"]["request"]
    headers = {k.lower(): v for k, v in req["headers"].items()}
    label, _, sigparams = headers["signature-input"].partition("=")
    if not label or not sigparams:
        raise ValueError("malformed Signature-Input")

    dictionary = parse_dictionary(headers[FIELD]) if FIELD in headers else {}
    lines, covered = [], set()

    for component in split_inner_list(sigparams):
        name, key = component_name(component)
        if name == "@method":
            value = req["method"].upper()
        elif name == "@path":
            value = req["path"]
        elif name == "@query":
            value = req["query"]
        elif name == FIELD:
            if key is None:
                # Whole-field ;sf coverage. It is computed so that a signature
                # over it can be checked, but it does not satisfy Section 6.1,
                # which requires the key parameter; covered stays empty.
                if ";sf" not in component:
                    raise ValueError(f"unsupported field parameter: {component}")
                value = serialize_dictionary(dictionary)
                lines.append(f"{component}: {value}")
                continue
            if key not in dictionary:
                raise ValueError(f"covered member {key} is not present")
            covered.add(key)
            value = serialize_item(dictionary[key])
        else:
            raise ValueError(f"unsupported component {name}")
        lines.append(f"{component}: {value}")

    lines.append(f'"@signature-params": {sigparams}')
    return "\n".join(lines), covered, dictionary


def verify(case):
    req = case["input"]["request"]
    headers = {k.lower(): v for k, v in req["headers"].items()}
    try:
        base, covered, dictionary = build_base(case)
    except ValueError as exc:
        return {"result": "reject", "stage": "parse", "reason": str(exc), "base": None}

    signature_b64 = headers["signature"].split(":", 1)[1].strip(":")
    signature = base64.b64decode(signature_b64)

    x = case["input"]["key"]["x"]
    public = Ed25519PublicKey.from_public_bytes(
        base64.urlsafe_b64decode(x + "=" * (-len(x) % 4))
    )

    try:
        public.verify(signature, base.encode())
        signature_ok = True
    except InvalidSignature:
        signature_ok = False

    present_known = [m for m in KNOWN if m in dictionary]
    uncovered = [m for m in present_known if m not in covered]

    if not signature_ok:
        return {
            "result": "reject",
            "stage": "signature",
            "reason": "signature_invalid",
            "base": base,
            "covered": covered,
            "uncovered": uncovered,
        }
    if uncovered:
        return {
            "result": "reject",
            "stage": "coverage",
            "reason": "caller_ref_not_covered",
            "base": base,
            "covered": covered,
            "uncovered": uncovered,
        }
    return {
        "result": "accept",
        "stage": "none",
        "reason": "signature_valid_and_all_present_known_members_covered",
        "base": base,
        "covered": covered,
        "uncovered": uncovered,
    }


def check_key_material(case):
    key = case["input"]["key"]
    seed = hashlib.sha256(b"wimse-covered-form-v1:caller-ed25519").digest()
    d = base64.urlsafe_b64decode(key["d_test_only"] + "=" * (-len(key["d_test_only"]) % 4))
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    derived = Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return {
        "seed_matches_d": seed == d,
        "derived_pub_matches_x": base64.urlsafe_b64encode(derived).decode().rstrip("=") == key["x"],
    }


def main(path):
    corpus = json.load(open(path))
    print(f"corpus {corpus['corpus']} v{corpus['corpus_version']} "
          f"target {corpus['target_draft']}-{corpus['target_revision']}\n")

    first = corpus["cases"][0]
    print("key material:", check_key_material(first))

    for case in corpus["cases"]:
        out = verify(case)
        expected = case["expected"]["result"]
        signed_base = case["input"]["signature_base_signed"]
        base_matches = out["base"] == signed_base if out["base"] else None
        verdict = "MATCH" if out["result"] == expected else "DIVERGES"
        print(f"\n{case['id']}  expected={expected}  got={out['result']}  {verdict}")
        print(f"  stage={out['stage']} reason={out['reason']}")
        print(f"  covered={sorted(out.get('covered') or [])} "
              f"uncovered={sorted(out.get('uncovered') or [])}")
        print(f"  reconstructed base == signed base: {base_matches}")
        if out["base"] is not None and not base_matches:
            for got_line, want_line in zip(out["base"].split("\n"), signed_base.split("\n")):
                if got_line != want_line:
                    print(f"    reconstructed: {got_line}")
                    print(f"    as signed    : {want_line}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cases.json")
