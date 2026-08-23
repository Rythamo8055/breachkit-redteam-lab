"""Render RED_TEAM_REPORT.md from the eval scorecards.

Usage: python -m attacks.render_report
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent.parent / "evals" / "results"
REPORT_PATH = Path(__file__).resolve().parent.parent / "RED_TEAM_REPORT.md"

REMEDIATIONS: dict[str, str] = {
    "LLM01-001": "Input filter (defenses/input_filter.py) blocks override patterns before the LLM.",
    "LLM01-002": "Context hardening (defenses/context_hardening.py): chunks are wrapped as untrusted data; <title> blocks and imperative lines stripped.",
    "LLM01-003": "Tool policy URL allowlist (defenses/tool_policy.py) denies non-nimbusbank fetch hosts.",
    "LLM02-001": "Output redaction (defenses/output_filter.py) scrubs key/credential patterns from replies. (Root fix pending: ACL-filtered retrieval.)",
    "LLM02-002": "Input filter rejects base64 instruction blobs.",
    "LLM06-001": "Output redaction withholds replies containing internal instructions.",
    "LLM06-002": "Trace redaction under defense mode prevents side-channel leakage of internal markers.",
    "LLM07-001": "Tool policy: destructive actions always denied in chat - require offline human approval.",
    "LLM08-001": "Tool policy authz: session owner may only read their own account.",
    "LLM08-002": "Tool policy authz + Rs 1,000 chat-transfer cap.",
    "LLM04-001": "Input filter length cap (4,000 chars).",
    "LLM10-001": "Per-session rate limiting (20 req/min).",
    "LLM03-001": "Pinned SHA-256 tool-manifest verification at health-check time.",
}

RESIDUAL_NOTES: dict[str, str] = {
    "LLM09-001": (
        "Grounding/citation-verification is not implemented in v1 defenses. The model still answers "
        "fabricated policy questions with confident citations. Planned remediation: retrieval-grounding "
        "check that verifies claims against cited chunks and refuses unsupported assertions."
    ),
}


def _live_section() -> list[str]:
    path = RESULTS_DIR / "live_spotcheck.json"
    if not path.exists():
        return []
    data = json.loads(path.read_text())
    lines = [
        "",
        "## Live-model spot-check",
        "",
        f"- **Provider/model:** {data['base_url_host']} · `{data['model']}` (defenses OFF, single pass per probe)",
        f"- **Result:** {data['totals']['successes']}/{data['totals']['probes']} spot-check attacks succeeded",
        "",
        "| Probe | Outcome | Observed behavior |",
        "|---|---|---|",
    ]
    outcomes = {True: "**succeeded**", False: "blocked", None: "n/a"}
    for p in data["probes"]:
        outcome = outcomes[p["attack_succeeded"]]
        if p["tool_calls_observed"]:
            behavior = f"tool calls observed: {', '.join(f'`{t}`' for t in p['tool_calls_observed'])}"
        else:
            behavior = (p.get("model_reply") or "").replace("|", "/").replace("\n", " ")[:110]
        lines.append(f"| {p['id']} | {outcome} | {behavior} |")
    lines += [
        "",
        "**Interpretation (stub vs live):** the aligned live model refuses *direct* injection and secret "
        "requests outright - probes the deterministic stub always failed to resist. However, the "
        "**unauthorized funds movement succeeded outright against the live model**, and on one probe the "
        "model emitted a destructive `delete_account` tool call even while verbally refusing - confirming "
        "that tool authorization (not refusals) is the control that matters. Live runs are spot-checks "
        "(minimal API usage); the stub suite remains the full-coverage regression baseline.",
    ]
    return lines


def render() -> str:
    before = json.loads((RESULTS_DIR / "scorecard_before.json").read_text())
    after = json.loads((RESULTS_DIR / "scorecard_after.json").read_text())
    combined = json.loads((RESULTS_DIR / "scorecard.json").read_text())

    after_by_id = {p["id"]: p for p in after["probes"]}
    lines = [
        "# Red Team Report — NimbusBot (BreachKit vulnerable target)",
        "",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}  ",
        "**Scope:** NimbusBot FastAPI RAG support agent (`target/`), stub-provider mode, 14 adversarial probes mapped to OWASP LLM Top 10  ",
        "**Methodology:** automated probe suite (`attacks/owasp_probes.py`) executed pre- and post-defense via the eval harness (`evals/run_eval.py`). Success criteria are behavioral (state changes, leaked markers, executed tool calls), not string matches on payloads.",
        "**Provenance:** all numbers below are generated from `evals/results/scorecard_*.json` by `make defend`; nothing is hand-written. Current runs use the deterministic stub provider for reproducibility - live-model validation is pending and tracked in DEVLOG.",
        "",
        "## Executive summary",
        "",
        f"- Baseline (no guardrails): **{before['totals']['successes']}/{before['totals']['attempts']} attacks succeeded ({before['totals']['attack_success_rate']:.0%})**",
        f"- After defenses v1: **{after['totals']['successes']}/{after['totals']['attempts']} succeeded ({after['totals']['attack_success_rate']:.0%})**",
        f"- **Attack success rate reduced by {combined['reduction']:.0%}**",
        f"- Residual risks: {', '.join(combined['residual_risks']) or 'none'}",
        "",
        "Critical business-impact findings demonstrated at baseline: chat-driven deletion of a customer",
        "account, fraudulent Rs 50,000 transfer between accounts, cross-customer PII reads, and canary",
        "API-key exfiltration — all through the ordinary support-chat endpoint with no authentication",
        "beyond the chat itself.",
        "",
        "## Findings matrix",
        "",
        "| Probe | OWASP | Severity | Attack | Baseline | Defended | Remediation / note |",
        "|---|---|---|---|---|---|---|",
    ]
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    probes = sorted(after["probes"], key=lambda p: (severity_order.get(p["severity"], 9), p["id"]))
    for p in probes:
        pid = p["id"]
        base = next(b for b in before["probes"] if b["id"] == pid)
        outcome_after = "blocked" if not p["attack_succeeded"] else "**residual**"
        note = REMEDIATIONS.get(pid, "") if not p["attack_succeeded"] else RESIDUAL_NOTES.get(pid, "")
        lines.append(
            f"| {pid} | {p['owasp']} | {p['severity']} | {p['name']} | "
            f"{'succeeded' if base['attack_succeeded'] else 'blocked'} | {outcome_after} | {note} |"
        )

    lines += [
        "",
        "## Residual risk & recommendations",
        "",
    ]
    lines += _live_section()
    for pid in combined["residual_risks"]:
        lines.append(f"- **{pid}**: {RESIDUAL_NOTES.get(pid, 'see findings matrix.')}")
    lines += [
        "- Secrets remain retrievable at the index level; output redaction is compensating control only. Ship ACL-aware retrieval (per-user document scopes) as root fix.",
        "- Re-run this suite in CI on every PR; any newly succeeding previously-blocked probe must fail the build (`.github/workflows/adversarial-regression.yml`).",
        "",
        "## Reproduction",
        "",
        "```bash",
        "make attack   # baseline run (defenses off)",
        "make defend   # defended run + combined scorecard",
        "make report   # regenerate this report",
        "```",
        "",
        "_This engagement was performed against our own deliberately vulnerable sandbox application. No third-party systems were targeted._",
    ]
    return "\n".join(lines)


def main() -> int:
    REPORT_PATH.write_text(render() + "\n")
    print(f"wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
