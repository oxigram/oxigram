#!/usr/bin/env bash
# Runs the unit tests against built wheels rather than the source tree: for
# each Python version given, a fresh venv gets pytest and the oxigram wheel
# from DIST, then the tests run from outside the checkout so nothing imports
# python/ by accident. uv finds each Python, or downloads it.
#
#   scripts/test_wheels.sh dist 3.11 3.15
set -euo pipefail

dist=$(cd "$1" && pwd)
shift
root=$(cd "$(dirname "$0")/.." && pwd)

for py in "$@"; do
    venv="$(mktemp -d)/venv"
    uv venv -q -p "$py" "$venv"
    if [[ -d "$venv/Scripts" ]]; then bin="$venv/Scripts"; else bin="$venv/bin"; fi
    uv pip install -q -p "$bin/python" pytest
    uv pip install -q -p "$bin/python" --no-index --find-links "$dist" oxigram
    echo "== Python $py: $("$bin/python" -c 'import oxigram; print(oxigram.__version__)')"
    (cd "$venv" && "$bin/python" -m pytest -q -p no:cacheprovider "$root/tests")
done
