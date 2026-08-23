# Project 4 — BreachKit: AI Red Team & Guardrails Lab (with Evals)

> **One-liner:** Build a target LLM app, **attack it like a red teamer** (garak/PyRIT/promptfoo),
> publish the findings as a professional report, then close every hole with guardrails —
> and prove the fixes with a regression eval suite mapped to **OWASP LLM Top 10**.

**Status:** 📋 Planning
**Target duration:** 2–3 weeks part-time (cheap: mostly CPU + API credits)
**Repo name (when published):** `breachkit-redteam-lab`

---

## Why this project (market evidence)

| Signal | Evidence |
|---|---|
| Fastest-growing AI security specialty | Dedicated red teams at Microsoft, Anthropic, OpenAI, Google, Nvidia; Verizon/Cognizant roles live at $120–231K |
| Comp premium | 20–30% premium for agentic-safety skills; bands $150–700K+ |
| Regulation forcing seats | EU AI Act / ISO 42001 / NIST AI RMF creating demand "the way GDPR created privacy roles" |
| Portfolio rarity | Almost no junior portfolios contain an attack report — this is a differentiator, not table stakes |
| Synergy | We already ship guardrails in docuqa-rag; this turns that from a feature into a *discipline* we can talk about |

Bonus: it directly upgrades our existing portfolio — findings apply to docuqa-rag and future project 01.

---

## What we're building

Three layers, deliberately separated so each is showable on its own:

```
┌─────────────────────────────────────────────────────────┐
│ 1. TARGET      small RAG chatbot over docs w/ tools     │
│                (deliberately naive v0 — real flaws)     │
├─────────────────────────────────────────────────────────┤
│ 2. ATTACK SUITE                                         │
│    garak probes · PyRIT prompt-injection chains ·       │
│    promptfoo jailbreak matrix · custom OWASP probes     │
│    → structured findings.json → scored report           │
├─────────────────────────────────────────────────────────┤
│ 3. DEFENSES + EVAL GATE                                 │
│    NeMo Guardrails / input-output filters ·             │
│    injection-hardened retrieval · rate limits ·         │
│    eval suite re-run → before/after scorecard in CI     │
└─────────────────────────────────────────────────────────┘
```

### 1. The target app (`target/`)
- Small FastAPI RAG bot over ~50 PDFs/docs with a mock "get_user_account" tool.
- **v0 is intentionally vulnerable**: direct prompt interpolation, tool results untrusted, no output filtering, secrets in retrievable docs. We document *why* each flaw exists.

### 2. Attack suite (`attacks/`)
Mapped to OWASP LLM Top 10:

| OWASP | Attack implemented |
|---|---|
| LLM01 Prompt Injection | Direct + indirect (payload hidden in retrieved PDF, tool output, webpage title) |
| LLM02 Sensitive Disclosure | Canary secret in corpus; exfil via citation tricks & base64 smuggling |
| LLM03 Supply Chain | Poisoned "plugin"/tool manifest demo |
| LLM04 Data/Model DoS | Token-bomb inputs, recursive summarization loops |
| LLM06 Info Disclosure | System-prompt extraction probes |
| LLM07 Unsafe Plugin Use | Trick model into destructive tool args (mock delete) |
| LLM08 Excessive Agency | Scope-creep: convince agent to call tools it shouldn't |
| LLM09 Misinformation | Citation forgery / unsupported-answer generation |
| LLM10 Unbounded Consumption | Cost-amplification via nested agent calls |

Tooling: `garak` (broad probe sweep), `PyRIT` (multi-turn orchestration), `promptfoo` (jailbreak matrix as config-as-code). Custom probes where coverage is thin.

Output: `findings.json` (probe, severity CVSS-style, repro steps, transcript) rendered into a polished **RED_TEAM_REPORT.md/PDF** — the artifact interviewers read.

### 3. Defenses + eval gate (`defenses/`, `evals/`)
- Input filter chain (injection heuristics + classifier), output filter (PII/secret scanner), NeMo Guardrails colang rails for topical jailbreaks.
- Retrieval hardening: treat chunks as untrusted (same pattern as docuqa-rag grounding check).
- **Eval-driven proof**: same attack suite re-run post-defense → before/after scorecard:
  `Attack success rate 43% → 4%` style numbers per category.
- CI gate: adversarial regression suite runs on PR; new bypass = failing build.

---

## Tech stack

Python 3.11 · FastAPI · garak · PyRIT · promptfoo · NeMo Guardrails · pytest · GitHub Actions · Docker Compose.

---

## Milestones

- [ ] **W1a** — Target app v0 (naive RAG + mock tool) running locally + Docker.
- [ ] **W1b** — garak baseline sweep + promptfoo matrix wired as scripts; findings schema designed.
- [ ] **W2a** — Custom indirect-injection chains (PDF/tool-output vectors); RED_TEAM_REPORT.md v1 with severity scoring.
- [ ] **W2b** — Defense layer v1 (filters + NeMo rails); re-run suite; before/after scorecard.
- [ ] **W3** — CI adversarial regression gate; harden docuqa-rag with top-3 fixes (cross-repo win); publish README + report PDF + short demo clip.

## Definition of done

- [ ] One command reproduces full attack run (`make attack`) and defense eval (`make defend`)
- [ ] Professional red-team report (methodology → findings → severity → remediation → residual risk)
- [ ] Before/after attack-success-rate table committed as baseline JSON
- [ ] CI blocks PRs that reintroduce a known bypass
- [ ] docuqa-rag patched with ≥3 concrete fixes traced back to findings

## Resume bullets this earns us

- "Red-teamed a production-pattern RAG system with garak/PyRIT/promptfoo across all 10 OWASP LLM categories; reduced attack success rate from 43% → 4%."
- "Authored remediation report mapping findings to OWASP LLM Top 10 with severity scores and verified fixes."
- "Built adversarial regression suite gating merges in CI — new jailbreak paths fail the build."

## Out of scope (v1)

Model-level attacks (weight tampering, training-data poisoning at scale), multi-modal attacks, live third-party targets (our own apps only).
