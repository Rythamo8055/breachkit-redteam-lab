# DEVLOG — BreachKit: AI Red Team & Guardrails Lab

A build journal for `breachkit-redteam-lab` (Project 4, per [PLAN.md](PLAN.md)).

Each entry records **what** was built, **why** decisions were made (including the
conversations that led to them), and **what's next** — newest entries first.
Timestamps are IST (UTC+5:30).

---

## 2026-08-23 — Project kickoff: repo init + tooling setup

### What we did

- Reviewed the existing plan (`PLAN.md`) via a codebase exploration. Confirmed the
  repo is a planning stub — no code yet; everything below is greenfield work.
- Initialized a fresh git repository inside this directory (`02-redteam-guardrails/`)
  on branch `master`.
- Installed agent skills at project level (`.agents/skills/`):
  - `fastapi/fastapi@fastapi` — official FastAPI skill (8.1K installs)
  - `wshobson/agents@fastapi-templates` — FastAPI templates (23.2K installs)
- Created this devlog as the running record of the build.

### Decisions & rationale

1. **Separate git repo instead of working inside the parent monorepo.**
   The parent workspace (`development_walkins/`) is already one large git repo
   containing many unrelated projects. PLAN.md's "definition of done" calls for
   publishing this as its own repo (`breachkit-redteam-lab`), so we initialized a
   standalone repo here from day one to keep history clean and portable.
2. **Skill selection — quality bar over quantity.**
   We searched the skills ecosystem (`npx skills find`) for fastapi, llm-security,
   and pytest/testing skills. The LLM-security and pytest results all came from
   unknown authors with <150 installs, so they failed our verification bar (1K+
   installs, reputable source). We skipped them because strong security skills are
   already available locally in the workspace (`security-audit`,
   `security-pen-testing`, `autopentestx`). Only the two high-install,
   well-sourced FastAPI skills were installed.
3. **Devlog-first workflow.**
   Per the kickoff conversation: every working session gets an entry here covering
   what was built, why decisions were made, a summary of the relevant discussion,
   and timestamped next steps. Rationale: this is a portfolio project aimed at
   AI-security roles — the decision trail is part of the story the repo tells.

### Conversation summary (kickoff)

Goal agreed: build the BreachKit lab end-to-end — deliberately vulnerable target
RAG app → red-team attack suite → guardrails → regression evals mapped to OWASP
LLM Top 10 — while maintaining this devlog throughout ("vibecoding" sessions with
the agent doing the heavy lifting). Setup order agreed: skills → git repo →
devlog → then implementation.

### Next steps

- [ ] Scaffold project skeleton: `target/`, `attacks/`, `defenses/`, `evals/`
- [ ] Python 3.11 environment + `requirements.txt` / `pyproject.toml`
      (FastAPI, garak, PyRIT, promptfoo, NeMo Guardrails, pytest)
- [ ] Build target v0: naive FastAPI RAG chatbot (~50 docs) with mock
      `get_user_account` tool — intentionally vulnerable, no guardrails
- [ ] First entry point runnable: `uvicorn target.app:app`
- [ ] Baseline attack run + first `findings.json`

---
