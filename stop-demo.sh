#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
exec python3 "$PWD/deploy/docker-lab/launch.py" --stop
