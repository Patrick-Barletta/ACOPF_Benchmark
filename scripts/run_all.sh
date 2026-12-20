#!/usr/bin/env bash
# The full run plan of BENCHMARK_PROTOCOL.md, section 7, for the open-source arms.
# Edit CASES, REPEATS and CORES to taste BEFORE the first run, not after seeing numbers.
set -euo pipefail
cd "$(dirname "$0")/.."
CASES="ACTIVSg200 ACTIVSg500 ACTIVSg2000 ACTIVSg10k"
REPEATS="0 1 2"
CORES=8                      # physical cores for the side-by-side CPU arm
JULIA="${JULIA:-julia}"
PY="${PY:-python3}"
EXA="$JULIA --project=julia/env"
OUT=results

for r in $REPEATS; do
  for c in $CASES; do
    for w in W1 W2 W3; do
      $EXA julia/run_exa.jl --instances instances --out $OUT --case $c --workload $w --arm madnlp_gpu --repeat $r
      $EXA julia/run_exa.jl --instances instances --out $OUT --case $c --workload $w --arm madnlp_gpu --preset condensed --repeat $r
      $EXA julia/run_exa.jl --instances instances --out $OUT --case $c --workload $w --arm madnlp_cpu --repeat $r
      $EXA julia/run_exa.jl --instances instances --out $OUT --case $c --workload $w --arm ipopt_exa --repeat $r
      if [ $w != W1 ]; then
        scripts/run_parallel.sh $CORES $EXA julia/run_exa.jl --instances instances --out $OUT --case $c --workload $w --arm ipopt_exa --repeat $r
      fi
    done
    $EXA julia/run_exa_stacked.jl --instances instances --out $OUT --case $c --arm madnlp_gpu --repeat $r
    $EXA julia/run_exa_stacked.jl --instances instances --out $OUT --case $c --arm madnlp_gpu --preset condensed --repeat $r
  done
done

"$PY" tools/verify_solutions.py --instances instances --results $OUT/*.jsonl
"$PY" tools/score.py --instances instances --verified $OUT/*.verified.jsonl --out report.md
