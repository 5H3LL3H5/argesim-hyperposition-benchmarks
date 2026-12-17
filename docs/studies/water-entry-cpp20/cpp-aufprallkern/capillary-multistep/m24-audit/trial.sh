#!/bin/sh
set -eu
cd "$(dirname "$0")"
sha256sum -c results/criteria.sha256
grep -qx 'PASS sharp transport controls' results/controls.txt
grep -q '^M22 PASS:' results/two-front.txt
grep -q '^PLIC_same_carriers_height_support=' results/inspect.txt
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT
"${CXX:-g++}" -std=c++20 -O3 -Wall -Wextra -Wpedantic -Werror trial.cpp -o "$b/trial"
cd results
case "${3:-}" in
    corner) grep -q '^PASS directional' controls.txt
            "$b/trial" "$1" "$2" corner > "corner-$1-$2.txt" ;;
    "") "$b/trial" "$1" "$2" > "trial-$1-$2.txt" ;;
    *) exit 1 ;;
esac
