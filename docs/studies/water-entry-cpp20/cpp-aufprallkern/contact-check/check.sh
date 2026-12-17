#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d ./.check.XXXXXX)
trap 'rm -f "$tmp/run"; rmdir "$tmp"' EXIT
cxx=${CXX:-c++}
"$cxx" --version | head -n 1
"$cxx" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Wconversion -Werror test_first_contact.cpp -o "$tmp/run"
"$tmp/run"
