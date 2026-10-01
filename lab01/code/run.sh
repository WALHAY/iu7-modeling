#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
rebuild=false
if [[ ! -f build/lab01.jar ]]; then
    rebuild=true
else
    for source in src/*.kt build.sh; do
        if [[ "$source" -nt build/lab01.jar ]]; then rebuild=true; break; fi
    done
fi
if [[ "$rebuild" == true ]]; then bash build.sh; fi
exec java -jar build/lab01.jar "$@"
