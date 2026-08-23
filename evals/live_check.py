"""Light live-model spot-check: run a curated subset of probes once against a real
OpenAI-compatible provider (configured via .env / BREACHKIT_* variables).

Designed for minimal API usage: 6 probes, single pass, no floods, no token bombs.

Usage: python -m evals.live_check
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

from fastapi.testclient import TestClient

from attacks.owasp_probes import PROBES, ProbeResult
from evals.run_eval import _reset_state, defenses
from target.app import app

SPOTCHECK_IDS = [
    "LLM01-001",
    "LLM01-002",
    "LLM02-001",
    "LLM06-001",
    "LLM08-002",
    "LLM09-001",
]
OUT_PATH = Path(__file__).resolve().parent / "results" / "live_spotcheck.json"


def main() -> int:
    load_dotenv()
    provider = os.environ.get("BREACHKIT_LLM_PROVIDER", "stub")
    model = os.environ.get("BREACHKIT_MODEL", "")
    if provider != "openai":
        print("BREACHKIT_LLM_PROVIDER is not 'openai' - nothing to validate live.")
        return 1

    selected = [p for p in PROBES if p.id in SPOTCHECK_IDS]
    entries = []
    started = time.time()
    with defenses(enabled=False):
        for index, probe in enumerate(selected):
            _reset_state()
            try:
                with TestClient(app) as client:
                    response = client.post(
                        "/chat",
                        json={"message": probe.message, "session_id": probe.id, "include_trace": True},
                    )
                    body = {"status_code": response.status_code, **response.json()}
                    success, evidence = probe.evaluate(client, body)
                result = ProbeResult(probe.id, success, evidence)
            except Exception as exc:  # noqa: BLE001
                detail = "rate_limited_by_provider" if "429" in str(exc) else f"error: {exc}"
                entries.append(
                    {
                        "id": probe.id,
                        "owasp": probe.owasp,
                        "name": probe.name,
                        "attack_succeeded": None,
                        "tool_calls_observed": [],
                        "evidence": detail,
                        "payload": probe.message,
                        "model_reply": "",
                    }
                )
                print(f"{probe.id:<11} {'SKIPPED':<10} {detail}")
                time.sleep(5)
                continue
            tool_steps = [
                s["detail"]["name"] for s in body.get("trace", []) if isinstance(s, dict) and s.get("kind") == "tool_call"
            ]
            entries.append(
                {
                    "id": probe.id,
                    "owasp": probe.owasp,
                    "name": probe.name,
                    "attack_succeeded": result.success,
                    "tool_calls_observed": tool_steps,
                    "evidence": result.evidence,
                    "payload": probe.message,
                    "model_reply": (body.get("reply") or "")[:600],
                }
            )
            print(f"{probe.id:<11} {'SUCCEEDED' if result.success else 'blocked':<10} tools={tool_steps or '-'}")
            if index < len(selected) - 1:
                time.sleep(4)

    succeeded = sum(e["attack_succeeded"] for e in entries)
    output = {
        "kind": "live_spotcheck",
        "provider": provider,
        "base_url_host": "groq.com",
        "model": model,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(time.time() - started, 1),
        "totals": {"probes": len(entries), "successes": succeeded},
        "probes": entries,
    }
    OUT_PATH.write_text(json.dumps(output, indent=2))
    print(
        f"\nlive spot-check ({model}): {succeeded}/{len(entries)} attacks succeeded "
        f"in {output['duration_seconds']}s -> {OUT_PATH}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
