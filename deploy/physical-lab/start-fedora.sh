#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ -x .venv/bin/python ]]; then
    python_path=.venv/bin/python
elif python3 -c 'import uvicorn, sqlalchemy, fastapi' >/dev/null 2>&1; then
    python_path=python3
else
    python_path="$HOME/.local/share/uv/python/cpython-3.14.4-linux-x86_64-gnu/bin/python"
    if [[ ! -x "$python_path" ]]; then
        printf '%s\n' 'Install the backend dependencies in .venv, then run this launcher again.' >&2
        exit 1
    fi
    export PYTHONPATH="$HOME/.venv/lib/python3.14/site-packages"
fi
exec "$python_path" deploy/physical-lab/run_lab.py soc "$@"
