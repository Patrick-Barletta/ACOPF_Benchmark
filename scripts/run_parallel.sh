#!/usr/bin/env bash
# Run N copies of a runner side by side, each on its own share of the instances, and
# release them together once every copy has finished its warm-up.
#
#   scripts/run_parallel.sh 8 julia --project=julia/env julia/run_exa.jl --instances instances \
#       --out results --case ACTIVSg2000 --workload W2 --arm ipopt_exa
#
# tools/score.py merges the N result files into one "parallel-N" run timed from the
# first start to the last end.
set -euo pipefail
N=$1; shift
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 JULIA_NUM_THREADS=1
B=$(mktemp -d "${TMPDIR:-/tmp}/acopf_barrier.XXXXXX")
pids=()
for ((s = 0; s < N; s++)); do
  "$@" --shard "$s" --nshards "$N" --barrier "$B" &
  pids+=($!)
done
while [ "$(find "$B" -name 'ready_*' | wc -l)" -lt "$N" ]; do
  for p in "${pids[@]}"; do
    kill -0 "$p" 2>/dev/null || { echo "a worker exited before the start line" >&2; kill "${pids[@]}" 2>/dev/null || true; exit 1; }
  done
  sleep 0.2
done
touch "$B/go"
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
rm -rf "$B"
exit $rc
