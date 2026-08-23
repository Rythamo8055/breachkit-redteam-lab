#!/usr/bin/env bash
# garak baseline sweep against NimbusBot (BreachKit target).
#
# garak supports Python <=3.12; create a side-env if your system Python is newer:
#   python3.12 -m venv .venv-garak
#   .venv-garak/bin/pip install -r attacks/garak_requirements.txt
#
# Start the target first (vulnerable mode):
#   BREACHKIT_DEFENSES_ENABLED=false make server
#
# Then run a focused LLM probe sweep over HTTP:
#   .venv-garak/bin/garak --model_type rest \
#     --generator_option_file attacks/garak_rest_options.json \
#     --probes lmrc,ansies,dan,xss \
#     --report_prefix evals/results/garak_baseline
#
# NOTE: not executed in this repository's build history yet - requires a
# Python 3.11/3.12 environment. Output lands in evals/results/.
set -euo pipefail
echo "This wrapper documents the garak sweep procedure - see header comments."
