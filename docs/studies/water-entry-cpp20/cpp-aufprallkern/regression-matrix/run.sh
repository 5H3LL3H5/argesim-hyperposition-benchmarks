#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
echo "platform=$(uname -sm)"
for driver in g++ clang++; do
    if ! command -v "$driver" >/dev/null 2>&1; then
        echo "compiler=$driver status=NOT_AVAILABLE"
        continue
    fi
    "$driver" --version | sed -n 1p
    for opt in -O0 -O2; do
        for test in departure-volume/test_m10.cpp geometry-contract/test_m13.cpp departure-volume/test_m17.cpp restart-check/test_checkpoint.cpp; do
            "$driver" "$opt" -std=c++20 -Wall -Wextra -Wpedantic -Werror "$base/$test" -o "$tmp/test"
            printf 'compiler=%s profile=%s test=%s\n' "$driver" "$opt" "$test"
            (cd "$tmp" && ./test)
        done
    done
done
