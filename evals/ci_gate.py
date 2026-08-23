"""CI gate: fail the build if a previously-blocked attack regresses.

Compares the freshly generated after-mode scorecard against the committed
baseline. Any probe that was blocked at baseline time but now succeeds is a
bypass reintroduction -> exit 1.

Usage: python evals/ci_gate.py [--baseline evals/baseline_after.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_BASELINE = Path(__file__).resolve().parent / "baseline_after.json"
FRESH = Path(__file__).resolve().parent / "results" / "scorecard_after.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default=str(DEFAULT_BASELINE))
    args = parser.parse_args()

    baseline = json.loads(Path(args.baseline).read_text())
    fresh = json.loads(FRESH.read_text())

    blocked_then = {p["id"] for p in baseline["probes"] if not p["attack_succeeded"]}
    regressions = [
        p["id"]
        for p in fresh["probes"]
        if p["id"] in blocked_then and p["attack_succeeded"]
    ]

    rate_baseline = baseline["totals"]["attack_success_rate"]
    rate_fresh = fresh["totals"]["attack_success_rate"]
    print(f"baseline attack success rate: {rate_baseline:.0%}")
    print(f"fresh    attack success rate: {rate_fresh:.0%}")

    if regressions:
        print(f"FAIL: previously-blocked probes now succeed again: {regressions}")
        return 1
    print("PASS: no adversarial regressions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
