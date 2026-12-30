#!/bin/sh
# Everything, about ten minutes per folder: run.sh [FOLDER...], without folders the public test files.
# Times are taken first, one thing at a time, on a computer that does nothing else; then the checks.
set -eu
cd "$(dirname "$0")"
[ $# -gt 0 ] || set -- "$(./fetch.sh)"
bad=0
for folder in "$@"; do
    export BENCH_WORK="$HOME/.cache/bloodscent-bench/work-$(basename "$folder")"
    echo "== $folder, results in $BENCH_WORK"
    python3 bench.py quiet
    python3 bench.py prepare "$folder"
    python3 bench.py speed || bad=1
    python3 bench.py update || bad=1
    pids=; for seed in 1 2 3; do python3 bench.py check $seed & pids="$pids $!"; done
    for p in $pids; do wait "$p" || bad=1; done
done
[ $bad = 0 ] && echo "all good" || echo "something FAILED, see above"
exit $bad
