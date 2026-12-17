#!/bin/sh
set -eu
cd "$(dirname "$0")"
b=$(mktemp -d)
trap 'rm -rf "$b"' EXIT
build(){
    "${CXX:-g++}" -std=c++20 -O3 -Wall -Wextra -Wpedantic -Werror "$1" -o "$b/$2"
}
mkdir -p results
sha256sum -c results/criteria.sha256
build controls.cpp controls
"$b/controls" > results/controls.txt
build ../../geometry-si/test_m22.cpp m22
"$b/m22" > results/two-front.txt
cat results/controls.txt results/two-front.txt
build inspect.cpp inspect
(cd results && "$b/inspect" > inspect.txt)
cat results/inspect.txt
