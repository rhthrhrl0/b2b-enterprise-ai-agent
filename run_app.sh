#!/usr/bin/env bash
# 프로젝트 venv(.python-version) 기준 Streamlit 실행 — 로그는 이 터미널 stderr에 출력됩니다.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUNBUFFERED=1
exec python -u -m streamlit run app.py --server.headless true
