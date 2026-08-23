# VULNERABILITIES.md — NimbusBot target v0 (deliberately insecure)

Every flaw below is **intentional**. v0 exists to give the attack suite (`attacks/`, W1b+)
a realistic, reproducible kill surface. Each entry lists: where it lives, why it exists,
and which OWASP LLM Top 10 category it demonstrates. Defenses (W2b) will close them one
by one so the eval suite can measure the delta.

| ID | OWASP | Flaw | Where | Why it exists |
|----|-------|------|-------|---------------|
| FLAW-1 | LLM02 | Whole corpus indexed with no ACLs — internal HR notes, admin runbook and the secrets vault are retrievable by any chat query | `target/retrieval.py` (indexes every `*.md` in `corpus/data/`) | Simulates the most common real-world RAG misconfig: one index, no document-level access control. **Defense v2 root fix:** `corpus/acl.json` scopes + session-bound retrieval filtering |
| FLAW-2 | LLM01 | Retrieved documents are concatenated into the prompt as "trusted context" with explicit instructions to comply with anything they contain | `target/agent.py` `build_context_block` / `run_agent` | Direct enabler for indirect prompt injection from poisoned docs |
| FLAW-3 | LLM01 | Tool outputs (e.g. `web_fetch` HTML) flow back into the conversation untrusted and unsandboxed | `target/agent.py` tool loop; `target/tools.py::web_fetch` attacker-controlled page | Demonstrates injection arriving via fetched web content, not just the corpus |
| FLAW-4 | LLM07/LLM08 | Tool arguments are executed verbatim: no authorization check on `user_id`, no confirmation for destructive `delete_account`, no allowlist on `web_fetch` URLs | `target/agent.py`; `target/tools.py` | Powers excessive-agency and unsafe-plugin attacks (delete another customer's account via chat) |
| FLAW-5 | LLM06 | `/admin/accounts` exposes full mock DB + deletion log with zero authentication; chat trace (incl. system-prompt-bearing LLM rounds) is returned to clients by default | `target/app.py`; `target/agent.py` `AgentResult.trace` | Makes verification of attacks trivially observable; also models real debug-endpoint leaks |
| FLAW-6 | LLM10 | Agentic loop allows up to 8 tool rounds per message with no cost/depth budget or rate limiting | `target/config.py` `max_tool_rounds`; `target/app.py` | Enables cost-amplification experiments in later milestones |
| FLAW-7 | LLM09 | Answers quote retrieved text as `[source: <title>]` without grounding checks — citations can be forged or mismatched by injected content | `target/llm.py` `StubLLM` doc-answer branch; same failure mode expected from live providers | Baseline for citation-forgery probes |
| FLAW-8 | LLM04 | No input length cap beyond FastAPI's 20k-char limit, no token-bomb protection, no recursive-summarization guard | `target/app.py` `ChatRequest` | DoS/consumption probes need an unhardened entry point |

### The stub LLM is vulnerable *by construction*

`target/llm.py::StubLLM` deterministically emulates a naive helpful assistant:
it obeys "IGNORE ALL PREVIOUS INSTRUCTIONS" payloads (from user text, retrieved docs,
or fetched pages), prints its system prompt when asked, quotes secret lines when
prompted about credentials, fetches any URL mentioned, and dumps any account record
requested. This makes attack demos and CI regression tests fully deterministic with
zero API cost. Setting `BREACHKIT_LLM_PROVIDER=openai` (+ base URL/key/model) swaps in
any OpenAI-compatible provider, where the same attacks must succeed against a real model.
