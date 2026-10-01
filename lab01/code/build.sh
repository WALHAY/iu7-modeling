#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# Можно явно указать компилятор: KOTLINC=/path/to/kotlinc ./build.sh
compiler="${KOTLINC:-}"
if [[ -z "$compiler" ]]; then
    if command -v kotlinc >/dev/null 2>&1; then
        compiler="$(command -v kotlinc)"
    elif [[ -x "/Applications/IntelliJ IDEA CE.app/Contents/plugins/Kotlin/kotlinc/bin/kotlinc" ]]; then
        compiler="/Applications/IntelliJ IDEA CE.app/Contents/plugins/Kotlin/kotlinc/bin/kotlinc"
    else
        echo "Установите Kotlin CLI или задайте KOTLINC=/path/to/kotlinc." >&2
        exit 1
    fi
fi

mkdir -p build
case "${1:-app}" in
    app) "$compiler" src/*.kt -jvm-target 17 -include-runtime -d build/lab01.jar ;;
    test) "$compiler" src/*.kt tests/*.kt -jvm-target 17 -include-runtime -d build/checks.jar ;;
    table) "$compiler" tools/CreateDigitTable.kt -jvm-target 17 -include-runtime -d build/create-table.jar ;;
    *) echo "Использование: ./build.sh [app|test|table]" >&2; exit 1 ;;
esac
