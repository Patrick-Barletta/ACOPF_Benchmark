# acopf-bench-v1: a verified GPU AC-OPF throughput benchmark

This repository holds the protocol, tools, open-source solver runners and complete results of a head-to-head AC optimal power flow benchmark. It compares **ArcWake**, a proprietary batched GPU AC-OPF solver from TierZero Solutions, with **MadNLP / CuMadNLP + ExaModels** (on GPU and CPU) and **Ipopt**.

All arms solved the same canonical instances, built from the public ACTIVSg200, ACTIVSg500, ACTIVSg2000 and ACTIVSg10k synthetic grids, cold-started in double precision (FP64) at a tolerance of 10⁻⁸, on one NVIDIA RTX 5090. A single neutral verifier in this repository judged every solution from every arm. The protocol, the counting rule and eight numerical predictions were frozen on 15 December 2026, before any arm ran.

## Results on ACTIVSg10k

| Workload | ArcWake | Best open-source arm | ArcWake's lead (solver / end to end) |
|---|---:|---:|---:|
| W2: 64 load scenarios | 47.99 solves/s | 0.666 (MadNLP GPU, condensed, 64 stacked) | 72× / 27× |
| W3: 64 single-line outages | 65.16 solves/s | 0.318 (MadNLP GPU, default, one at a time) | 205× / 70× |
| W1: one base-case solve | — | — | 6.1× (1.5× to 6.3× across the four grids) |

Two further ratios for W2, from the optional chunk-size sweep:

- **60× / 22×** against the fastest MadNLP stacking size that completed in all three repeats (condensed preset, 16 stacked, 0.80 solves/s).
- **About 232×** counting every run of the pre-registered 64-stacked configuration, including the one that stalled at its time cap.

Every arm's reported successes were checked by the verifier: **0 of 28,146 primary solves were reported as solved but failed verification.** Four of the eight frozen predictions held, one of them in part. The full tables, the scored predictions and every deviation are in [`docs/BENCHMARK_RESULTS.md`](docs/BENCHMARK_RESULTS.md).

Preprint: *A Verified GPU AC-OPF Throughput Benchmark on Synthetic Grids up to 10,000 Buses: ArcWake, MadNLP, and Ipopt* — DOI to be added.

## What is in this repository

| Path | Contents |
|---|---|
| `docs/BENCHMARK_PROTOCOL.md` | The frozen protocol, with the predictions recorded before any run. Unmodified since the freeze. |
| `docs/BENCHMARK_RESULTS.md` | All results, primary and optional, with provenance and deviations. |
| `docs/MADNLP_SETTINGS_REVIEW.md` | The exact MadNLP / CuMadNLP configuration, written for review by its maintainers. |
| `docs/ARCWAKE_ADAPTER.md` | The two file formats any solver writes to join the benchmark. |
| `docs/RUNNING.md` | How to build the instances and run the open-source arms yourself. |
| `config/suite.toml` | Source cases with pinned SHA-256 hashes, workload sizes, seeds and verification tiers. |
| `tools/` | Instance builder, neutral verifier, scorer and the AC evaluator they share. |
| `julia/` | Runners for Ipopt, MadNLP (CPU and GPU, one at a time and stacked) and PowerModels, with pinned `Manifest.toml` environments. |
| `scripts/` | Case download, side-by-side CPU launcher, VRAM logger and the full run plan. |
| `tests/selftest_pypower.py` | Checks the Python side with PYPOWER, no Julia and no GPU. |
| `instances/manifest.json` | The manifest of all 5,425 canonical instances, with each instance's hash. |
| `results/` | Every result file of every arm, raw (`.jsonl`) and verified (`.verified.jsonl`), plus logs and GPU memory traces. |
| `SHA256SUMS.txt` | Hashes of every file in the repository. |

## What is not in this repository

- **ArcWake's source code and binary.** ArcWake is proprietary. Every ArcWake result header records the frozen commit (`27d7f4d5`), the binary's SHA-256 and the solver header's SHA-256.
- **Solution vectors.** Result files reference `solutions/...` files holding each solve's voltages and generator outputs. They are too large for this repository. <!-- TODO: if published, add "They are archived at [Zenodo DOI]." -->
- **Three driver wrappers** (`run_primary.sh`, `run_optional_with_vram.sh`, `run_madnlp_vram_nopool.sh`). They ran outside the frozen tag so that it stayed clean; their hashes are listed in `docs/BENCHMARK_RESULTS.md`, Section 1.
- **The source cases and generated instances.** `scripts/fetch_cases.sh` downloads the four cases from MATPOWER 8.1, and `tools/make_instances.py` refuses any file whose hash differs from the one pinned in `config/suite.toml`. The instances it then builds match `instances/manifest.json`.

## Checking the results

Check that every file is intact:

```
sha256sum -c SHA256SUMS.txt
```

Re-score the shipped results into the summary tables (Python 3.11 or later, with numpy). This needs only the manifest, not the instances:

```
python3 tools/score.py --instances instances --verified results/results_primary/*.verified.jsonl --out report.md
```

Rebuild the instances (needed to rerun any arm, or to re-verify a solution). The rebuilt files match the hashes in `instances/manifest.json`:

```
scripts/fetch_cases.sh
python3 tools/make_instances.py --config config/suite.toml --out instances
```

Re-verifying a shipped result also needs its solution vectors (see above).

To rerun the open-source arms, see [`docs/RUNNING.md`](docs/RUNNING.md). CPU timings depend on the linear solver: this run used MUMPS, because no HSL licence was available.

## Limitations

All four grids are synthetic, and all runs used one machine. ArcWake was compiled against CUDA runtime 13.0 and MadNLP ran on CUDA runtime 13.5. Third parties can rerun the open-source arms and the verifier, but cannot reproduce ArcWake's timings. The MadNLP configuration is offered to its maintainers for comment in [`docs/MADNLP_SETTINGS_REVIEW.md`](docs/MADNLP_SETTINGS_REVIEW.md); any change they suggest will be run and reported alongside the original.

## Licence and attribution

Code (`tools/`, `julia/`, `scripts/`, `tests/`) is released under the MIT licence; see [`LICENSE`](LICENSE). Documents and results (`docs/`, `results/`, `instances/manifest.json`) are released under CC BY 4.0; see [`LICENSE-DATA.md`](LICENSE-DATA.md).

The instances are derived from the ACTIVSg synthetic grids of the Texas A&M University Electric Grid Test Case Repository, distributed with MATPOWER: A. B. Birchfield, T. Xu, K. M. Gegner, K. S. Shetye and T. J. Overbye, "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," *IEEE Transactions on Power Systems*, vol. 32, no. 4, pp. 3258–3265, July 2017.

To cite this benchmark, see [`CITATION.cff`](CITATION.cff).

© 2026 TierZero Solutions, Inc.
