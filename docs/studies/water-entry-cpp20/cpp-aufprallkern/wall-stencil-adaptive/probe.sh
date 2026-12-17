#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"${CXX:-c++}" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror probe-cap.cpp -o "$tmp/t"
"$tmp/t" "$@"
