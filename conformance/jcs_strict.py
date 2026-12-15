#!/usr/bin/env python3
"""Strict RFC 8785 canonicalization for NTI signed payloads.

Why this exists
---------------
`validate.py` hashes audit events with `json.dumps(sort_keys=True)`. That is close
to RFC 8785 (JCS) but not the same function, and the differences are exactly the
ones that make two implementations disagree about a signature that both believe
they produced:

* Python sorts object keys by Unicode code point; JCS sorts by UTF-16 code unit.
  The two orders differ for keys containing characters above U+FFFF.
* Python writes floats with its own exponent formatting (`1e-07`); JCS requires
  the ECMAScript `Number::toString` form (`1e-7`), and `1.0` as `1`.
* Python's `json.loads` silently keeps the last of a set of duplicate keys; JCS
  is defined over I-JSON, which forbids duplicates.
* Python ints are arbitrary precision, so `9007199254740993` survives parsing
  intact here and arrives as `9007199254740992` in any IEEE-754 parser. Two
  parsers, two different signed bytes, one valid-looking signature each.

A verifier that accepts any of these is not checking the same document the
signer signed. This module is the single implementation both sides are meant to
share, and `conformance/jcs-vectors/canonicalization-vectors.json` is the shared
test set that says what "the same document" means.

Two profiles
------------
`canonicalize(value)` is plain JCS over a parsed Python value.

`canonicalize_strict(value)` is the profile NTI signed payloads use: JCS, plus
the rejection of anything whose meaning depends on the parser. Non-integral
numbers are refused rather than formatted, because a monetary amount is not a
binary float and formatting it one way in Python and another in Node is how a
receipt stops verifying after a language upgrade. Amounts are decimal strings;
counts are safe integers.

Normative text: `docs/cen/draft-cwa-specification.md` Clause 10.
"""

from __future__ import annotations

import json
import re
from typing import Any

MAX_SAFE_INTEGER = 2**53 - 1
MIN_SAFE_INTEGER = -(2**53 - 1)

TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
DECIMAL_RE = re.compile(r"^-?(?:0|[1-9]\d*)(?:\.\d+)?$")

_SHORT_ESCAPES = {
    0x08: "\\b",
    0x09: "\\t",
    0x0A: "\\n",
    0x0C: "\\f",
    0x0D: "\\r",
}


class CanonicalizationError(ValueError):
    """The value cannot be canonicalized, or is not the value that was signed.

    `reason` is the stable machine-readable code the shared vectors use, so that a
    Python and a Node implementation can be compared on *why* they refused and
    not only on the fact that they did.
    """

    def __init__(self, message: str, reason: str = "not-a-json-value") -> None:
        super().__init__(message)
        self.reason = reason


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    seen: dict[str, Any] = {}
    for key, value in pairs:
        if key in seen:
            raise CanonicalizationError(
                f"duplicate object key {key!r}: JCS is defined over I-JSON, which forbids it",
                "duplicate-key",
            )
        seen[key] = value
    return seen


def _reject_constant(name: str) -> Any:
    raise CanonicalizationError(
        f"{name} is not a JSON value; JCS has no representation for it", "not-json"
    )


def parse_strict(text: str) -> Any:
    """Parse JSON text, refusing what a lenient parser would silently accept."""
    if text.startswith("\ufeff"):
        raise CanonicalizationError(
            "leading byte-order mark: JCS input is UTF-8 without a BOM", "byte-order-mark"
        )
    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as err:
        raise CanonicalizationError(f"not valid JSON: {err}", "not-json") from err


def _escape_string(value: str) -> str:
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as err:
        raise CanonicalizationError(
            f"string {value!r} is not valid Unicode (lone surrogate); it cannot be signed",
            "invalid-unicode",
        ) from err
    out = ['"']
    for char in value:
        code = ord(char)
        if char == '"':
            out.append('\\"')
        elif char == "\\":
            out.append("\\\\")
        elif code in _SHORT_ESCAPES:
            out.append(_SHORT_ESCAPES[code])
        elif code < 0x20:
            out.append(f"\\u{code:04x}")
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def _es_number(value: float) -> str:
    """Format a finite double as ECMAScript `Number::toString` does.

    The rules are the ones in ECMA-262 `Number::toString`: fixed notation for
    decimal exponents in (-6, 21], exponential outside it, and the shortest
    digit string that round-trips. Python's `repr` already supplies the shortest
    digits; only the placement of the decimal point and the exponent spelling
    differ, and that difference is what breaks cross-language signatures.
    """
    if value == 0:
        return "0"  # -0.0 is "0" in JCS, not "-0"
    sign = "-" if value < 0 else ""
    mantissa, _, exponent = repr(abs(value)).partition("e")
    exp = int(exponent) if exponent else 0
    whole, _, fraction = mantissa.partition(".")
    digits = whole + fraction
    point = len(whole)
    power = exp - (len(digits) - point)

    digits = digits.lstrip("0")
    stripped = len(digits) - len(digits.rstrip("0"))
    digits = digits.rstrip("0") or "0"
    power += stripped

    k = len(digits)
    n = power + k
    if k <= n <= 21:
        body = digits + "0" * (n - k)
    elif 0 < n <= 21:
        body = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        body = "0." + "0" * (-n) + digits
    elif k == 1:
        body = digits + "e" + ("+" if n - 1 >= 0 else "-") + str(abs(n - 1))
    else:
        body = digits[0] + "." + digits[1:] + "e" + ("+" if n - 1 >= 0 else "-") + str(abs(n - 1))
    return sign + body


def _number(value: Any, strict: bool) -> str:
    if isinstance(value, bool):
        raise CanonicalizationError("bool reached the number formatter")
    if isinstance(value, int):
        if not MIN_SAFE_INTEGER <= value <= MAX_SAFE_INTEGER:
            raise CanonicalizationError(
                f"integer {value} is outside the IEEE-754 safe range: another parser would read "
                "a different value. Send it as a decimal string.",
                "unsafe-integer",
            )
        return str(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise CanonicalizationError("NaN and Infinity are not JSON values", "not-json")
        if strict and value != int(value):
            raise CanonicalizationError(
                f"non-integral number {value!r}: binary floats are not canonicalizable across "
                "languages. Send it as a decimal string.",
                "non-integral-number",
            )
        return _es_number(value)
    raise CanonicalizationError(f"{type(value).__name__} is not a JSON value")


def _utf16_sort_key(key: str) -> bytes:
    try:
        return key.encode("utf-16-be")
    except UnicodeEncodeError as err:
        raise CanonicalizationError(
            f"object key {key!r} is not valid Unicode", "invalid-unicode"
        ) from err


def canonicalize(value: Any, *, strict: bool = False) -> str:
    """Return the JCS (or strict-profile) text of a parsed JSON value."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _escape_string(value)
    if isinstance(value, (int, float)):
        return _number(value, strict)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(canonicalize(item, strict=strict) for item in value) + "]"
    if isinstance(value, dict):
        for key in value:
            if not isinstance(key, str):
                raise CanonicalizationError(
                    f"object key {key!r} is not a string; JSON object keys are strings"
                )
        members = (
            _escape_string(key) + ":" + canonicalize(value[key], strict=strict)
            for key in sorted(value, key=_utf16_sort_key)
        )
        return "{" + ",".join(members) + "}"
    raise CanonicalizationError(f"{type(value).__name__} is not a JSON value")


def canonicalize_strict(value: Any) -> str:
    """The profile NTI signed payloads use. See the module docstring."""
    return canonicalize(value, strict=True)


def check_timestamp(value: Any, field: str = "timestamp") -> str:
    """A frozen timestamp: RFC 3339, UTC, `Z`, seconds or exactly three fractional digits."""
    if not isinstance(value, str) or not TIMESTAMP_RE.match(value):
        raise CanonicalizationError(
            f"{field} {value!r} is not a frozen timestamp: it must be UTC, end in 'Z', and carry "
            "either no fractional seconds or exactly three digits"
        )
    return value


def check_digest(value: Any, field: str = "digest") -> str:
    """A frozen digest: `sha256:` then 64 lowercase hex digits."""
    if not isinstance(value, str) or not DIGEST_RE.match(value):
        raise CanonicalizationError(
            f"{field} {value!r} is not a frozen digest: it must be 'sha256:' and 64 lowercase hex "
            "digits, with no uppercase and no whitespace"
        )
    return value


def check_decimal(value: Any, field: str = "amount", max_scale: int = 18) -> str:
    """A frozen decimal: a string, no exponent, no leading zeros, bounded scale."""
    if not isinstance(value, str) or not DECIMAL_RE.match(value):
        raise CanonicalizationError(
            f"{field} {value!r} is not a frozen decimal string: no exponent, no leading zeros, "
            "and it must be a string rather than a number"
        )
    scale = len(value.partition(".")[2])
    if scale > max_scale:
        raise CanonicalizationError(f"{field} {value!r} carries {scale} fractional digits")
    return value


FROZEN_SUFFIXES = (
    ("_at", check_timestamp),
    ("_digest", check_digest),
    ("_hash", check_digest),
    ("_root", check_digest),
    ("_amount", check_decimal),
)


def check_frozen_fields(value: Any, *, path: str = "$") -> None:
    """Refuse a payload whose time, digest or amount fields are not in frozen form.

    Called before signing and before verifying. The convention is by field name,
    because that is the only thing a verifier can rely on across implementations:
    `*_at` is a timestamp, `*_digest` / `*_hash` / `*_root` is a digest,
    `*_amount` is a decimal string. A `null` is allowed anywhere, since an absent
    observation is a fact the receipt records.
    """
    if isinstance(value, dict):
        for key, item in value.items():
            if item is None:
                continue
            for suffix, check in FROZEN_SUFFIXES:
                if key.endswith(suffix):
                    check(item, f"{path}.{key}")
                    break
            else:
                check_frozen_fields(item, path=f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            check_frozen_fields(item, path=f"{path}[{index}]")


def sha256_digest(data: bytes) -> str:
    """The `sha256:`-prefixed digest form frozen fields use."""
    import hashlib

    return "sha256:" + hashlib.sha256(data).hexdigest()
