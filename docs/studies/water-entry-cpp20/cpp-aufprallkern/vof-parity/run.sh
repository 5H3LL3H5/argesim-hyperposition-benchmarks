#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
"${CXX:-c++}" -std=c++20 -O2 -Wall -Wextra -Wpedantic -Werror \
    test_vof_parity.cpp -o "$work/vof-parity"
PYTHONDONTWRITEBYTECODE=1 "${PYTHON:-python3}" compare_vof.py "$work/vof-parity" --python-fixture transport_vof.original.py
