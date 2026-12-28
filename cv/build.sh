#!/bin/bash
set -eu
cd "$(dirname "$0")"
envdir="$(git rev-parse --absolute-git-dir)/cv-env"
if [ ! -x "$envdir/bin/python" ]; then
    python3 -m venv "$envdir"
fi
if ! "$envdir/bin/python" -c 'import pikepdf, pyrage' 2>/dev/null; then
    "$envdir/bin/python" -m pip install pikepdf pyrage
fi
exec "$envdir/bin/python" protect.py "$@"
