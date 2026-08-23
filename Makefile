.PHONY: help setup corpus server attack defend report test ci clean

help:
	@echo "setup   - create venv and install deps"
	@echo "server  - run the vulnerable target on :8000"
	@echo "attack  - baseline eval (defenses off) -> evals/results/scorecard_before.json"
	@echo "defend  - full before/after eval -> evals/results/scorecard.json"
	@echo "report  - regenerate RED_TEAM_REPORT.md from scorecards"
	@echo "test    - pytest suite"
	@echo "ci      - test + defended eval + regression gate"

setup:
	python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'

corpus:
	.venv/bin/python -m target.corpus.scripts.build_corpus

server:
	.venv/bin/uvicorn target.app:app --port 8000

demo:
	.venv/bin/python -m demo.run_demo

attack:
	BREACHKIT_DEFENSES_ENABLED=false .venv/bin/python -m evals.run_eval --mode before

defend:
	.venv/bin/python -m evals.run_eval --mode both

report:
	.venv/bin/python -m attacks.render_report

test:
	.venv/bin/python -m pytest -q

ci: test defend
	.venv/bin/python evals/ci_gate.py

tunnels:
	cloudflared tunnel --url http://localhost:8000
