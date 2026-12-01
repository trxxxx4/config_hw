#!/bin/sh
set -eu
script_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
if [ -x "$script_dir/.venv/bin/python3" ]; then
    exec "$script_dir/.venv/bin/python3" "$script_dir/src/main.py" "$@"
fi
exec python3 "$script_dir/src/main.py" "$@"
