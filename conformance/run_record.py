#!/usr/bin/env python3
"""Write and check a signed record of one conformance run.

A run record says: at this commit, these checks ran, and these were their
results. It is signed with Ed25519 over the canonical JSON of its body, so one
changed byte anywhere — a count, a claim, the commit — makes the signature fail.
Nothing here needs a network, and nothing here needs to trust the machine that
ran it, provided the reader has the public key out of band.

    python conformance/run_record.py make --out run.json [--key FILE] [--commit SHA]
    python conformance/run_record.py verify run.json [--pinned conformance/keys/run-record-2026.json]
    python conformance/run_record.py self-test          # tamper controls

`make` runs the checks itself and records their exit status, so the record
cannot claim a pass that did not happen: the status in the record is the status
the process returned.

The signing key is 32 bytes of hex. With `--key`, the run is attributed to that
key and a reader who has its public key pinned knows who ran it. Without one, a
fresh key is generated and the record says so: the signature then proves the
bytes are intact, not who wrote them. A record with no signature at all is
refused by `verify` rather than counted as a pass.

`verify --pinned` checks the record against a published key file and fails when
the record names any other key, or when it was signed outside that key's window.
The window is what lets a key be retired without invalidating the records it
already signed: `until` closes it for new records and leaves old ones verifiable.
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
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)

SCHEMA = "nti.conformance-run/1"
PINNED_SCHEMA = "nti.run-record-keys/1"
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


def verify(record: dict, pinned: dict | None = None) -> dict:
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

    if pinned is not None:
        failures.extend(pinned_failures(pinned, signature, str(body.get("generated_at", ""))))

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
        # A record that failed a check does not get to say whose run it was.
        "identity": "unverified" if failures else body.get("identity"),
        "failures": failures,
    }


def pinned_failures(pinned: dict, signature: dict, generated_at: str) -> list[str]:
    """Why this record does not come from the pinned key, in the window claimed."""
    if pinned.get("schema") != PINNED_SCHEMA:
        return [f"E_HEAD_UNVERIFIED: pinned file is not {PINNED_SCHEMA}"]
    entry = next(
        (k for k in pinned.get("keys") or [] if k.get("key_id") == signature.get("key_id")),
        None,
    )
    if entry is None:
        return ["E_HEAD_UNVERIFIED: the record names a key that is not pinned"]
    if base64.b64encode(
        Ed25519PublicKey.from_public_bytes(
            base64.b64decode(str(entry.get("public_key", "")), validate=True)
        ).public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("ascii") != str(signature.get("public_key")):
        return ["E_HEAD_UNVERIFIED: the pinned key_id carries a different key"]
    day = generated_at[:10]
    if not day or day < str(entry.get("from", "")):
        return ["E_HEAD_UNVERIFIED: signed before the pinned key was in use"]
    until = entry.get("until")
    if until is not None and day > str(until):
        return ["E_HEAD_UNVERIFIED: signed after the pinned key was retired"]
    return []


def self_test() -> int:
    """Tamper with a good record and confirm each change is refused."""
    key = Ed25519PrivateKey.from_private_bytes(secrets.token_bytes(32))
    other = Ed25519PrivateKey.from_private_bytes(b"\x01" * 32)
    good = make("0" * 40, key, attributed=False)
    pinned = {
        "schema": PINNED_SCHEMA,
        "keys": [
            {
                "key_id": good["signature"]["key_id"],
                "public_key": good["signature"]["public_key"],
                "from": good["generated_at"][:10],
                "until": None,
            }
        ],
    }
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

    # The pinned controls: right key passes, a stranger's key does not, and a key
    # retired before the record was signed does not either.
    strangers = make("0" * 40, other, attributed=False)
    retired = {
        "schema": PINNED_SCHEMA,
        "keys": [{**pinned["keys"][0], "until": "2000-01-01"}],
    }
    pinned_controls = {
        "the pinned key": (good, pinned, True),
        "a key that is not pinned": (strangers, pinned, False),
        "a key retired before this record": (good, retired, False),
    }
    for name, (record, keys, should_pass) in pinned_controls.items():
        ok = verify(record, keys)["ok"]
        verdict = "ok" if ok == should_pass else "WRONG"
        wrong += ok != should_pass
        print(f"{verdict:6} {name}: verified={ok}, expected={should_pass}")

    total = len(controls) + len(pinned_controls)
    print(f"{total - wrong} of {total} controls right")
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
    verify_cmd.add_argument("--pinned", help="a published key file the record must name")
    keygen_cmd = sub.add_parser("keygen", help="a new signing key, private half kept out of git")
    keygen_cmd.add_argument("--private", required=True, help="where to write the 32-byte seed")
    keygen_cmd.add_argument("--public", required=True, help="where to write the pinned key file")
    keygen_cmd.add_argument("--from", dest="start", default="", help="first day it is in use")
    sub.add_parser("self-test", help="tamper controls")
    args = parser.parse_args()

    if args.command == "self-test":
        return self_test()

    if args.command == "keygen":
        key = Ed25519PrivateKey.generate()
        public = _public(key)
        private_path = Path(args.private)
        seed = key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        private_path.write_text(seed.hex() + "\n", encoding="utf-8")
        private_path.chmod(0o600)
        start = args.start or datetime.now(timezone.utc).strftime("%Y-%m-%d")
        Path(args.public).write_text(
            json.dumps(
                {
                    "schema": PINNED_SCHEMA,
                    "keys": [
                        {
                            "key_id": key_id(public),
                            "public_key": base64.b64encode(public).decode("ascii"),
                            "from": start,
                            "until": None,
                        }
                    ],
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(json.dumps({"key_id": key_id(public), "from": start}))
        return 0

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

    pinned = (
        json.loads(Path(args.pinned).read_text(encoding="utf-8")) if args.pinned else None
    )
    result = verify(json.loads(Path(args.record).read_text(encoding="utf-8")), pinned)
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
