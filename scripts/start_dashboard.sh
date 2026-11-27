#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
exec "$ROOT/.venv-dashboard/bin/python" "$ROOT/scripts/dashboard_service.py" start
