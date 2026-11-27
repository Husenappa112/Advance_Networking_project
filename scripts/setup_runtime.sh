#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
UV="${UV:-}"
if [[ -z "$UV" ]]; then
    if command -v uv >/dev/null 2>&1; then
        UV="$(command -v uv)"
    elif [[ -x "$HOME/.local/bin/uv" ]]; then
        UV="$HOME/.local/bin/uv"
    else
        echo "uv is required. Install it from the official Astral uv release/package source, then rerun." >&2
        exit 1
    fi
fi

for spec in "3.13.7:.venv-dashboard:requirements.txt" "3.9.25:.venv-ryu39:requirements-ryu.txt"; do
    IFS=: read -r version environment requirements <<<"$spec"
    python="$ROOT/$environment/bin/python"
    if [[ ! -x "$python" ]]; then
        "$UV" venv --python "$version" "$ROOT/$environment"
    fi
    actual="$("$python" -c 'import platform; print(platform.python_version())')"
    if [[ "$actual" != "$version" ]]; then
        echo "$environment uses Python $actual; expected $version. Refusing to replace it automatically." >&2
        exit 1
    fi
    "$UV" pip sync --python "$python" "$ROOT/$requirements"
done

echo "Python dashboard and Ryu environments are ready."
echo "Mininet/Open vSwitch and privileged network setup are separate system prerequisites."
