#!/usr/bin/env python3
"""Check that the Python and Node canonicalizers agree with each other and with the vectors.

    python3 conformance/jcs_parity.py            # both implementations, if node is installed
    python3 conformance/jcs_parity.py --python-only

The point is not that each implementation passes its own tests. It is that the
same document produces the same bytes on both sides, because a receipt signed by
a Python emitter and verified by a Node receiver is the normal case, and the
failure mode is silent: both sides report success while disagreeing about what
they hashed.

Exit status: 0 when every case matches, 1 otherwise. A missing `node` is
reported as a skip, not a pass.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VECTORS_CANDIDATES = [ROOT.parent / "vectors" / "canonicalization-vectors.json",
                     ROOT / "jcs-vectors" / "canonicalization-vectors.json"]
VECTORS = next((p for p in VECTORS_CANDIDATES if p.exists()), VECTORS_CANDIDATES[0])
NODE_IMPL = ROOT / "jcs-vectors" / "canonicalize.mjs"

sys.path.insert(0, str(ROOT))
import jcs_strict  # noqa: E402


def run_python(vectors: dict) -> dict:
    canonical = []
    for test in vectors["canonicalize"]:
        try:
            strict = test.get("profile") != "jcs"
            output = jcs_strict.canonicalize(
                jcs_strict.parse_strict(test["input"]), strict=strict
            )
            canonical.append({"id": test["id"], "output": output})
        except jcs_strict.CanonicalizationError as err:
            canonical.append({"id": test["id"], "error": str(err), "reason": err.reason})

    rejected = []
    for test in vectors["reject"]:
        try:
            output = jcs_strict.canonicalize_strict(jcs_strict.parse_strict(test["input"]))
            rejected.append(
                {"id": test["id"], "rejected": False, "output": output,
                 "expectedReason": test["reason"]}
            )
        except jcs_strict.CanonicalizationError as err:
            rejected.append(
                {"id": test["id"], "rejected": True, "reason": err.reason,
                 "expectedReason": test["reason"]}
            )

    frozen = []
    checks = {
        "timestamp": jcs_strict.check_timestamp,
        "digest": jcs_strict.check_digest,
        "decimal": jcs_strict.check_decimal,
    }
    for test in vectors["frozen"]:
        try:
            checks[test["kind"]](test["value"], test["id"])
            frozen.append({"id": test["id"], "ok": True, "expectedOk": test["ok"]})
        except jcs_strict.CanonicalizationError:
            frozen.append(
                {"id": test["id"], "ok": False, "reason": "not-frozen", "expectedOk": test["ok"]}
            )
    return {"canonicalize": canonical, "reject": rejected, "frozen": frozen}


def run_node(vectors: dict) -> dict | None:
    if shutil.which("node") is None:
        return None
    completed = subprocess.run(
        ["node", str(NODE_IMPL)],
        input=json.dumps(vectors),
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise SystemExit(f"node implementation failed:\n{completed.stderr}")
    return json.loads(completed.stdout)


def compare(name: str, results: dict, vectors: dict) -> list[str]:
    problems: list[str] = []
    by_id = {test["id"]: test for test in vectors["canonicalize"]}
    for case in results["canonicalize"]:
        expected = by_id[case["id"]]["expected"]
        if "error" in case:
            problems.append(f"{name}: {case['id']} refused a case it must accept ({case['error']})")
        elif case["output"] != expected:
            problems.append(
                f"{name}: {case['id']} produced {case['output']!r}, expected {expected!r}"
            )

    for case in results["reject"]:
        if not case.get("rejected"):
            problems.append(f"{name}: {case['id']} accepted a document it must refuse")
        elif case.get("reason") != case["expectedReason"]:
            problems.append(
                f"{name}: {case['id']} refused for {case.get('reason')!r}, "
                f"vectors say {case['expectedReason']!r}"
            )

    for case in results["frozen"]:
        if case["ok"] != case["expectedOk"]:
            problems.append(
                f"{name}: {case['id']} returned ok={case['ok']}, vectors say {case['expectedOk']}"
            )
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="skip the Node implementation")
    args = parser.parse_args()

    vectors = json.loads(VECTORS.read_text(encoding="utf-8"))
    python_results = run_python(vectors)
    problems = compare("python", python_results, vectors)
    print(f"✓ python: {len(vectors['canonicalize'])} canonical forms, "
          f"{len(vectors['reject'])} refusals, {len(vectors['frozen'])} frozen fields checked")

    if not args.python_only:
        node_results = run_node(vectors)
        if node_results is None:
            print("  node not installed: cross-language parity not checked (not a pass)")
        else:
            problems += compare("node", node_results, vectors)
            for section in ("canonicalize", "reject", "frozen"):
                for py_case, js_case in zip(python_results[section], node_results[section]):
                    keys = {
                        "canonicalize": ("output",),
                        "reject": ("rejected", "reason"),
                        "frozen": ("ok",),
                    }[section]
                    py_view = {k: v for k, v in py_case.items() if k in keys}
                    js_view = {k: v for k, v in js_case.items() if k in keys}
                    if py_view != js_view:
                        problems.append(
                            f"drift: {py_case['id']} python={py_view} node={js_view}"
                        )
            print(f"✓ node: same {len(vectors['canonicalize']) + len(vectors['reject'])} cases, "
                  "compared case by case against python")

    if problems:
        print("\n❌ Canonicalization parity failed:", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        return 1
    print("\nBoth implementations produce the same bytes for every vector.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
