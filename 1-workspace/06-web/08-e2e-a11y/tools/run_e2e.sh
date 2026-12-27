#!/bin/sh
# Playwright の公式コンテナで、画面を出し、2 つのテストを N 回ずつ動かす。
#   sh 06-web/08-e2e-a11y/tools/run_e2e.sh 20
set -eu
N=${1:-20}
L=$(cd "$(dirname "$0")/.." && pwd)
docker run --rm --init --ipc=host -v "$L:/work" -w /work mcr.microsoft.com/playwright/python:v1.66.1-noble sh -c "
  pip install -q pytest-playwright==0.10.0 >/dev/null 2>&1
  python tools/serve.py 8765 >/dev/null 2>&1 &
  sleep 1
  python tools/e2e_report.py $N
"
