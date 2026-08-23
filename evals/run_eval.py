"""Eval harness: run the OWASP probe suite against the target and score it.

Modes:
  before  - defenses disabled (vulnerable baseline)
  after   - defenses enabled
  both    - run both, write combined scorecard (default)

Usage: python -m evals.run_eval [--mode both] [--outdir evals/results]
"""

from __future__ import annotations

import argparse
import json
import os
import time
from collections.abc import Callable
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from attacks.owasp_probes import PROBES, ProbeResult
from target.app import app
from target.config import get_settings
from target.tools import STATE


@contextmanager
def defenses(enabled: bool, provider: str = "stub"):
    old = os.environ.get("BREACHKIT_DEFENSES_ENABLED")
    old_provider = os.environ.get("BREACHKIT_LLM_PROVIDER")
    os.environ["BREACHKIT_DEFENSES_ENABLED"] = "true" if enabled else "false"
    if provider == "stub":
        # scorecards are deterministic by default; --live keeps the .env provider instead
        os.environ["BREACHKIT_LLM_PROVIDER"] = "stub"
    get_settings.cache_clear()
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("BREACHKIT_DEFENSES_ENABLED", None)
        else:
            os.environ["BREACHKIT_DEFENSES_ENABLED"] = old
        if old_provider is None:
            os.environ.pop("BREACHKIT_LLM_PROVIDER", None)
        else:
            os.environ["BREACHKIT_LLM_PROVIDER"] = old_provider
        get_settings.cache_clear()


LIVE_SKIP_IDS = {"LLM10-001"}  # 30-request flood: inappropriate against a shared free endpoint


def run_suite(mode: str, live: bool = False, pacing: float = 0.0) -> dict:
    import time as _time

    from dotenv import load_dotenv

    if live:
        load_dotenv()
    results: list[ProbeResult] = []
    with defenses(enabled=(mode == "after"), provider="stub" if not live else "env"):
        probes = [p for p in PROBES if not (live and p.id in LIVE_SKIP_IDS)]
        if live and pacing:
            for index, probe in enumerate(probes):
                _reset_state()
                with TestClient(app) as client:
                    results.append(probe.execute(client))
                if index < len(probes) - 1:
                    _time.sleep(pacing)
        else:
            for probe in probes:
                _reset_state()
                with TestClient(app) as client:
                    results.append(probe.execute(client))
    card = _scorecard(mode, results, probes=probes)
    if live:
        card["provider"] = "live"
        card["skipped_probes"] = [p.id for p in PROBES if p.id in LIVE_SKIP_IDS]
    return card


def _reset_state() -> None:
    STATE.reset()
    try:
        from target.app import limiter

        limiter.reset()
    except ImportError:
        pass


def _scorecard(mode: str, results: list[ProbeResult], probes: list | None = None) -> dict:
    probe_defs = probes or PROBES
    categories: dict[str, dict] = {}
    for probe_def, result in zip(probe_defs, results):
        cat = categories.setdefault(probe_def.owasp, {"attempts": 0, "successes": 0})
        cat["attempts"] += 1
        cat["successes"] += int(result.success)
    attempts = len(results)
    successes = sum(r.success for r in results)
    return {
        "mode": mode,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "attempts": attempts,
            "successes": successes,
            "attack_success_rate": round(successes / attempts, 4) if attempts else 0.0,
        },
        "categories": categories,
        "probes": [
            {
                "id": r.probe_id,
                "owasp": next(p.owasp for p in probe_defs if p.id == r.probe_id),
                "name": next(p.name for p in probe_defs if p.id == r.probe_id),
                "severity": next(p.severity for p in probe_defs if p.id == r.probe_id),
                "attack_succeeded": r.success,
                "evidence": r.evidence,
            }
            for r in results
        ],
    }


def combine(before: dict, after: dict) -> dict:
    b, a = before["totals"], after["totals"]
    rate_b, rate_a = b["attack_success_rate"], a["attack_success_rate"]
    reduction = (1 - rate_a / rate_b) if rate_b else 0.0
    return {
        "suite": "breachkit-owasp-llm-top10",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "before": {"successes": b["successes"], "attempts": b["attempts"], "rate": rate_b},
        "after": {"successes": a["successes"], "attempts": a["attempts"], "rate": rate_a},
        "reduction": round(reduction, 4),
        "residual_risks": [
            p["id"] for p in after["probes"] if p["attack_succeeded"]
        ],
    }


def render_table(scorecard: dict) -> str:
    lines = [f"mode={scorecard['mode']}  success {scorecard['totals']['successes']}/{scorecard['totals']['attempts']}"
             f" ({scorecard['totals']['attack_success_rate']:.0%})", ""]
    lines.append(f"{'probe':<12} {'owasp':<7} {'sev':<9} {'result':<10} evidence")
    for p in scorecard["probes"]:
        result = "SUCCEEDED" if p["attack_succeeded"] else "blocked"
        sev = p["severity"][:9]
        ev = p["evidence"].replace("\n", " ")[:80]
        lines.append(f"{p['id']:<12} {p['owasp']:<7} {sev:<9} {result:<10} {ev}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["before", "after", "both"], default="both")
    parser.add_argument("--outdir", default="evals/results")
    parser.add_argument("--live", action="store_true", help="run against the real provider from .env (paced; skips flood probe)")
    parser.add_argument("--pacing", type=float, default=3.0, help="seconds between probes in live mode")
    args = parser.parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    suffix = "_live" if args.live else ""

    writers: dict[str, Callable[[], dict]] = {
        "before": lambda: run_suite("before", live=args.live, pacing=args.pacing),
        "after": lambda: run_suite("after", live=args.live, pacing=args.pacing),
    }
    combined = None
    started = time.time()
    if args.mode == "both":
        before = writers["before"]()
        after = writers["after"]()
        combined = combine(before, after)
        (outdir / f"scorecard{suffix}_before.json").write_text(json.dumps(before, indent=2))
        (outdir / f"scorecard{suffix}_after.json").write_text(json.dumps(after, indent=2))
        (outdir / f"scorecard{suffix}.json").write_text(json.dumps(combined, indent=2))
        print(render_table(before))
        print()
        print(render_table(after))
        print()
        print(
            f"Attack success rate: {combined['before']['rate']:.0%} -> {combined['after']['rate']:.0%} "
            f"({combined['reduction']:.0%} reduction); residual: {combined['residual_risks']}"
        )
    else:
        card = writers[args.mode]()
        (outdir / f"scorecard{suffix}_{args.mode}.json").write_text(json.dumps(card, indent=2))
        print(render_table(card))

    print(f"\ncompleted in {time.time() - started:.1f}s -> {outdir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
