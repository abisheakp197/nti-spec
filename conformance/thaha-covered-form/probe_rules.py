#!/usr/bin/env python3
"""Rule probes for draft-thaha-wimse-agent-evidence-binding-05 Section 6.1.

The five corpus cases cover what the authors promised. These probes cover the
sentences around them: unknown members, an absent cd, and whole-field ;sf
coverage. Each probe is signed with the corpus test key and pushed through the
same verifier as the cases.

Usage: python3 probe_rules.py cases.json
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from verify_covered_form import build_base, verify

PARAMS = (";created=1795000000;expires=1795000300"
          ';nonce="cf0102030405060708090a0b0c0d0e0f"'
          ';tag="wimse-workload-to-workload"'
          ';wimse-aud="wimse://svcb.example.com/orders"')


def key():
    seed = hashlib.sha256(b"wimse-covered-form-v1:caller-ed25519").digest()
    private = Ed25519PrivateKey.from_private_bytes(seed)
    raw = private.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return private, base64.urlsafe_b64encode(raw).decode().rstrip("=")


def sign_case(template, dictionary, components):
    private, x = key()
    case = json.loads(json.dumps(template))
    headers = case["input"]["request"]["headers"]
    headers["aee-caller-ref"] = dictionary
    inner = " ".join(components)
    headers["signature-input"] = f"sig1=({inner}){PARAMS}"
    base, _, _ = build_base(case)
    signature = private.sign(base.encode())
    headers["signature"] = "sig1=:" + base64.b64encode(signature).decode() + ":"
    case["input"]["key"]["x"] = x
    return case


def main(path):
    corpus = json.load(open(path))
    template = corpus["cases"][0]
    full = template["input"]["request"]["headers"]["aee-caller-ref"]

    all_keys = ["es", "seq", "h", "txn", "cd"]
    covered_all = ['"@method"', '"@path"', '"@query"'] + [
        f'"aee-caller-ref";key="{k}"' for k in all_keys
    ]

    probes = [
        (
            "P1 unknown member present, not covered",
            "Section 6.1: unknown members are ignored and not bound",
            full + ', x-trace="abc"',
            covered_all,
            "accept",
        ),
        (
            "P2 cd absent, other four covered",
            "Section 6.1: cd is covered when present, not required when absent",
            'es="urn:example:evidence:caller", seq=42, '
            "h=:fhDKD2Axqpovw85kdKFKcm6t+7Gl+uiZmmLkFGrp4Ic=:, "
            'txn="txn-covered-0001"',
            ['"@method"', '"@path"', '"@query"']
            + [f'"aee-caller-ref";key="{k}"' for k in ["es", "seq", "h", "txn"]],
            "accept",
        ),
        (
            "P3 one known member dropped from coverage",
            "Section 6.1: present known member not covered MUST reject",
            full,
            ['"@method"', '"@path"', '"@query"']
            + [f'"aee-caller-ref";key="{k}"' for k in ["es", "seq", "h", "txn"]],
            "reject",
        ),
        (
            "P4 whole-field ;sf coverage only",
            "Section 6.1 names the key parameter; ;sf is a different covered form",
            full,
            ['"@method"', '"@path"', '"@query"', '"aee-caller-ref";sf'],
            "see note",
        ),
    ]

    for title, rule, dictionary, components, expected in probes:
        case = sign_case(template, dictionary, components)
        out = verify(case)
        print(f"\n{title}")
        print(f"  rule: {rule}")
        print(f"  expected: {expected}")
        print(f"  result: {out['result']} (stage={out['stage']}, reason={out['reason']})")

    # Negative control: the verifier must reject a one-bit change to a valid
    # signature, otherwise the accept results above prove nothing.
    case = sign_case(template, full, covered_all)
    good = case["input"]["request"]["headers"]["signature"]
    raw = bytearray(base64.b64decode(good.split(":", 1)[1].strip(":")))
    raw[0] ^= 0x01
    case["input"]["request"]["headers"]["signature"] = (
        "sig1=:" + base64.b64encode(bytes(raw)).decode() + ":"
    )
    out = verify(case)
    print("\nP5 one-bit signature flip (verifier negative control)")
    print("  expected: reject")
    print(f"  result: {out['result']} (stage={out['stage']}, reason={out['reason']})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cases.json")
