#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for arg in "$@"; do
    if [[ $arg == --show-access ]]; then
        exec python3 "$PWD/deploy/docker-lab/launch.py" "$@"
    fi
done
lab_python=${SOC_DEMO_PYTHON:-python3}
if [[ -z ${SOC_DEMO_PYTHON:-} && -x .venv/bin/python ]]; then
    lab_python=.venv/bin/python
elif [[ -z ${SOC_DEMO_PYTHON:-} ]] && ! python3 -c 'import uvicorn, fastapi, sqlalchemy' >/dev/null 2>&1; then
    lab_python="$HOME/.local/share/uv/python/cpython-3.14.4-linux-x86_64-gnu/bin/python"
    export PYTHONPATH="$HOME/.venv/lib/python3.14/site-packages"
fi
"$lab_python" -c 'import uvicorn, fastapi, sqlalchemy, httpx'
exec "$lab_python" "$PWD/deploy/docker-lab/launch.py" "$@"
