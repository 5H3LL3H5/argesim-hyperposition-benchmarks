#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "${1:-}" in
    "") flags="-O2" ;;
    --sanitize) flags="-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -fno-pie -no-pie" ;;
    *) echo "usage: $0 [--sanitize]" >&2; exit 2 ;;
esac
cxx=${CXX:-c++}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
"$cxx" --version | head -n 1
# flags is intentionally a split list of literal options from the case above.
"$cxx" -std=c++20 -Wall -Wextra -Wpedantic -Werror $flags test_sphere_traction.cpp -o "$tmp/traction-check"
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 "$tmp/traction-check"
