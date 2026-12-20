# Running acopf-bench

How to build the instances and run the open-source arms yourself. Run every command from the repository root. Read `docs/BENCHMARK_PROTOCOL.md` first: it fixes the model, the workloads, the timing and the counting rule.

## Steps

**1. Instances.** Python 3.11 or later with numpy.

```
scripts/fetch_cases.sh
python3 tools/make_instances.py --config config/suite.toml --out instances
```

At the default sizes this writes the 5,425 instances listed in `instances/manifest.json`. The builder refuses a source case whose hash differs from the one pinned in `config/suite.toml`.

**2. Self-test of the Python side (optional).**

```
pip install pypower
python3 tests/selftest_pypower.py --instances instances --case ACTIVSg200 --out results_selftest --limit 8
python3 tools/verify_solutions.py --instances instances --results results_selftest/*.jsonl
python3 tools/score.py --instances instances --verified results_selftest/*.verified.jsonl --out results_selftest/report.md
```

`pypower` and `pypower_batch` should verify on every solve, and `pypower_broken` on none.

**3. Julia environments.** Julia 1.11 or later.

```
julia julia/setup.jl --pm
```

**4. Smoke test.** One small instance through each arm, to check the environment before a long run.

```
E="julia --project=julia/env"
$E julia/run_exa.jl --instances instances --out results_smoke --case ACTIVSg200 --workload W1 --arm ipopt_exa
$E julia/run_exa.jl --instances instances --out results_smoke --case ACTIVSg200 --workload W1 --arm madnlp_cpu
$E julia/run_exa.jl --instances instances --out results_smoke --case ACTIVSg200 --workload W1 --arm madnlp_gpu
$E julia/run_exa.jl --instances instances --out results_smoke --case ACTIVSg200 --workload W1 --arm madnlp_gpu --preset condensed
$E julia/run_exa_stacked.jl --instances instances --out results_smoke --case ACTIVSg200 --arm madnlp_gpu --limit 8
julia --project=julia/env_pm julia/run_powermodels.jl --instances instances --out results_smoke --case ACTIVSg200 --workload W1
python3 tools/verify_solutions.py --instances instances --results results_smoke/*.jsonl
python3 tools/score.py --instances instances --verified results_smoke/*.verified.jsonl --out results_smoke/report.md
```

Pass conditions:

- Every arm's W1 solve verifies at the tight tier.
- The recomputed objectives agree. For reference, PYPOWER's solution of `ACTIVSg200__W1__base` verifies at `2.5e-8` with objective 27557.5709, and of `ACTIVSg500__W1__base` with objective 72578.2980.
- The stacked run's eight scenarios each verify against their own instance file.

If an arm's solution fails verification with a large violation, suspect ordering or units in that runner before suspecting the solver.

**5. Predictions.** Section 8 of the protocol holds the predictions recorded on 15 December. Add your own if you have any, and commit it before the first full run.

**6. Full run.**

```
scripts/run_all.sh
```

**7. Another solver.** ArcWake joined this way. Write the solver's results as `docs/ARCWAKE_ADAPTER.md` describes, into the same `results/` directory, then rerun the last two lines of `run_all.sh`.

## Notes

- The pinned package versions are ExaModels 0.15.0, ExaModelsPower 0.4.8, MadNLP and CuMadNLP 0.12.1. The GPU package was renamed from MadNLPGPU to CuMadNLP at 0.12, and ExaModelsPower's own README still shows the old name.
- Keep the two `Manifest.toml` files that `setup.jl` produces. They are part of the record.
- With an HSL licence, add `--linear-solver ma27` to the CPU arms and say so beside the numbers.
- Changing a workload size, a seed or a tier after seeing results makes a new suite version.
