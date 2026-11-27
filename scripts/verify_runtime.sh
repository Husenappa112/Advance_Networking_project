#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
missing=0

for environment in .venv-dashboard .venv-ryu39; do
    if [[ ! -x "$ROOT/$environment/bin/python" ]]; then
        echo "MISSING: $environment Python"
        missing=1
    fi
done
if (( missing != 0 )); then
    echo "Run scripts/setup_runtime.sh first."
    exit 1
fi

"$ROOT/.venv-dashboard/bin/python" -c 'import importlib.metadata; import flask; print("OK: Flask", importlib.metadata.version("flask"))'
"$ROOT/.venv-ryu39/bin/python" -c 'import eventlet, importlib.metadata, ryu.app.simple_switch_stp_13; print("OK: Ryu", importlib.metadata.version("ryu"), "Eventlet", importlib.metadata.version("eventlet"))'

for tool in mn ovs-vsctl ovs-ofctl; do
    if command -v "$tool" >/dev/null 2>&1; then
        echo "AVAILABLE: $tool ($(command -v "$tool"))"
    else
        echo "BLOCKED: $tool is not installed"
    fi
done
if [[ -x /usr/local/sbin/acn-network-control ]]; then
    echo "AVAILABLE: restricted ACN network helper"
else
    echo "BLOCKED: /usr/local/sbin/acn-network-control is not installed"
fi
if command -v node >/dev/null 2>&1; then
    NODE_BIN="$(command -v node)"
elif [[ -x "$HOME/.local/share/nodejs/node-v22.23.5-linux-x64/bin/node" ]]; then
    NODE_BIN="$HOME/.local/share/nodejs/node-v22.23.5-linux-x64/bin/node"
else
    NODE_BIN=""
fi
if [[ -n "$NODE_BIN" ]]; then
    echo "AVAILABLE: Node.js ($("$NODE_BIN" --version))"
else
    echo "BLOCKED: Node.js is unavailable; JavaScript syntax tests cannot run"
fi
