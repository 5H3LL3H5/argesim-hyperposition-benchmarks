#!/bin/sh
# Run only in a fresh directory. This is intentionally a bounded local suite.
set -eu
cd "$(dirname "$0")"
if [ -e results/trial-24-128.csv ]; then
    echo "Use a clean copy for this suite to preserve prior traces." >&2
    exit 1
fi
sh check.sh
rc=0
sh trial.sh 24 128 || rc=$?
test "$rc" = 2 && grep -q '^stop=unresolved donor normal accepted_before_stop=121' results/trial-24-128.txt || exit 1
sh trial.sh 24 128 corner
sh trial.sh 24 256
sh trial.sh 24 512
sh trial.sh 32 256
python3 -B verify.py -v
python3 -B verify.py
