#!/usr/bin/env python3
"""Write and check a signed record of one conformance run.

A run record says: at this commit, these checks ran, and these were their
results. It is signed with Ed25519 over the canonical JSON of its body, so one
changed byte anywhere — a count, a claim, the commit — makes the signature fail.
Nothing here needs a network, and nothing here needs to trust the machine that
ran it, provided the reader has the public key out of band.

    python conformance/run_record.py make --out run.json [--key FILE] [--commit SHA]
    python conformance/run_record.py verify run.json
    python conformance/run_record.py self-test          # tamper controls

`make` runs the checks itself and records their exit status, so the record
cannot claim a pass that did not happen: the status in the record is the status
the process returned.

The signing key is 32 bytes of hex. With `--key`, the run is attributed to that
key and a reader who has its public key pinned knows who ran it. Without one, a
fresh key is generated and the record says so: the signature then proves the
bytes are intact, not who wrote them. A record with no signature at all is
refused by `verify` rather than counted as a pass.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import platform
import secrets
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

SCHEMA = "nti.conformance-run/1"
HERE = Path(__file__).resolve().parent
#: The checks a record carries, and how each is run.
CHECKS = (
    ("validate", [sys.executable, str(HERE / "validate.py"), "--root", str(HERE.parent),
                  "--self-test"]),
    ("mutation_matrix", [sys.executable, str(HERE / "mutation_matrix.py")]),
)


def canonical(value: object) -> bytes:
    """Keys sorted, no whitespace, UTF-8: what the signature covers."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def key_id(public: bytes) -> str:
    return "sha256:" + hashlib.sha256(public).hexdigest()


def _public(key: Ed25519PrivateKey) -> bytes:
    return key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def run_check(name: str, command: list[str]) -> dict:
    """Run one check and report what it did, not what it should have done."""
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    tail = (completed.stdout + completed.stderr).strip().splitlines()[-1:] or [""]
    return {
        "check": name,
        "exit_code": completed.returncode,
        "passed": completed.returncode == 0,
        "last_line": tail[0][:200],
    }


def make(commit: str, key: Ed25519PrivateKey, attributed: bool) -> dict:
    claims = [run_check(name, command) for name, command in CHECKS]
    body = {
        "schema": SCHEMA,
        "run_id": secrets.token_hex(16),
        "commit": commit,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": f"{platform.system()}/{platform.machine()}/python{platform.python_version()}",
        "claims": claims,
        "identity": "pinned" if attributed else "ephemeral",
    }
    public = _public(key)
    return {
        **body,
        "signature": {
            "alg": "Ed25519",
            "key_id": key_id(public),
            "public_key": base64.b64encode(public).decode("ascii"),
            "value": base64.b64encode(key.sign(canonical(body))).decode("ascii"),
        },
    }


def verify(record: dict) -> dict:
    """Return the one line a reader gets: what was checked and what failed."""
    failures: list[str] = []
    signature = record.get("signature")
    if not isinstance(signature, dict) or signature.get("alg") != "Ed25519":
        return {"ok": False, "checks": [], "failures": ["E_SIGNATURE_INVALID: no signature"]}

    body = {name: value for name, value in record.items() if name != "signature"}
    try:
        public = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(str(signature["public_key"]), validate=True)
        )
        public.verify(
            base64.b64decode(str(signature["value"]), validate=True), canonical(body)
        )
    except (InvalidSignature, ValueError, KeyError):
        failures.append("E_SIGNATURE_INVALID: the body is not the body that was signed")
    if signature.get("key_id") != key_id(
        base64.b64decode(str(signature.get("public_key", "")), validate=True)
    ):
        failures.append("E_HEAD_UNVERIFIED: key_id is not the hash of the key presented")

    claims = body.get("claims") or []
    if not claims:
        failures.append("E_MANIFEST_PARTIAL: no check was recorded")
    for claim in claims:
        # An unexercised check is not a pass: it has to say it ran and what it returned.
        if not isinstance(claim.get("exit_code"), int):
            failures.append(f"E_MANIFEST_PARTIAL: {claim.get('check')} records no exit code")
        elif not claim.get("passed"):
            failures.append(f"E_NEGATIVE_CONTROL_INVALID: {claim.get('check')} failed")
    if body.get("schema") != SCHEMA:
        failures.append("E_MANIFEST_PARTIAL: unknown schema")

    return {
        "ok": not failures,
        "checks": [claim.get("check") for claim in claims],
        "commit": body.get("commit"),
        "run_id": body.get("run_id"),
        "failures": failures,
    }


def self_test() -> int:
    """Tamper with a good record and confirm each change is refused."""
    key = Ed25519PrivateKey.from_private_bytes(secrets.token_bytes(32))
    good = make("0" * 40, key, attributed=False)
    controls = {
        "untouched": (good, True),
        "a count changed": ({**good, "claims": [{**good["claims"][0], "passed": False}]}, False),
        "the commit changed": ({**good, "commit": "f" * 40}, False),
        "a claim dropped": ({**good, "claims": good["claims"][1:]}, False),
        "signature removed": ({k: v for k, v in good.items() if k != "signature"}, False),
        "key swapped": (
            {
                **good,
                "signature": {
                    **good["signature"],
                    "public_key": base64.b64encode(
                        _public(Ed25519PrivateKey.from_private_bytes(b"\x01" * 32))
                    ).decode("ascii"),
                },
            },
            False,
        ),
    }
    wrong = 0
    for name, (record, should_pass) in controls.items():
        ok = verify(record)["ok"]
        verdict = "ok" if ok == should_pass else "WRONG"
        wrong += ok != should_pass
        print(f"{verdict:6} {name}: verified={ok}, expected={should_pass}")
    print(f"{len(controls) - wrong} of {len(controls)} controls right")
    return 0 if wrong == 0 else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make_cmd = sub.add_parser("make", help="run the checks and write a signed record")
    make_cmd.add_argument("--out", required=True)
    make_cmd.add_argument("--key", help="32 bytes of hex: attribute the run to this key")
    make_cmd.add_argument("--commit", default="", help="the commit the run is about")
    verify_cmd = sub.add_parser("verify", help="check a record and say what fails")
    verify_cmd.add_argument("record")
    sub.add_parser("self-test", help="tamper controls")
    args = parser.parse_args()

    if args.command == "self-test":
        return self_test()

    if args.command == "make":
        if args.key:
            seed = bytes.fromhex(Path(args.key).read_text(encoding="utf-8").strip())
            key, attributed = Ed25519PrivateKey.from_private_bytes(seed), True
        else:
            key, attributed = Ed25519PrivateKey.generate(), False
        record = make(args.commit, key, attributed)
        Path(args.out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        result = verify(record)
        print(json.dumps({"record": args.out, "ok": result["ok"], "identity": record["identity"]}))
        return 0 if result["ok"] else 1

    result = verify(json.loads(Path(args.record).read_text(encoding="utf-8")))
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
