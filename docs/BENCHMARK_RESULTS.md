# AC-OPF Benchmark Results (`acopf-bench-v1` + Amendment 1)

This document records the counted results for `acopf-bench-v1` (with Amendment 1) across four synthetic transmission networks (`ACTIVSg200`, `ACTIVSg500`, `ACTIVSg2000`, `ACTIVSg10k`), three primary workloads (`W1`, `W2`, `W3`), and four separately reported optional tables (`W2x` batch scaling, warm-start + FP32 screening, declared loose tolerances, and `ACTIVSg10k` stacked chunk-capacity scaling with peak GPU VRAM).

The protocol specification in `BENCHMARK_PROTOCOL.md` (`sha256: 2e8c2d9bf35397605204f0bc12644af0a74471196b6bbf29b7a535acb34e80f2`) was left untouched. Primary and optional results are stored in separate directories and never pooled.

---

## 1. Provenance, Environment & Disclosures

- **Freeze tag & commit:** `acopf-bench-v1-freeze` at `27d7f4d5a9ba5827b51c1dbbf27b70964654262f`
- **Header audit:** `633 / 633` verified result files (`408` primary + `225` optional; `85,554` total solves) carry exact commit `27d7f4d5a9ba5827b51c1dbbf27b70964654262f`, with **`0` `-dirty` headers**.
- **Hardware:**
  - GPU: `NVIDIA GeForce RTX 5090` (`sm_120`, `32,607 MiB` = `31.84 GiB` VRAM, driver `610.88`, CUDA driver API `13.3`)
  - CPU: `AMD Ryzen 7 9800X3D` (`8` physical cores / `16` threads)
- **CUDA runtime & linear-solver disclosures (per protocol Section 4):**
  - **ArcWake** compiled with host `nvcc 13.0.88` (CUDA runtime `13.0`), using isolated headers under `acopf-bench/arcwake/include/dcf_grid/`.
  - **MadNLP / CuMadNLP** ran on Julia `1.12.4` with artifact CUDA runtime `13.5.0` (`CUDA.jl 6.6.0`) and `cuDSS 1.0.0` (`CUDSS.jl 1.1.0`), covering the two frozen presets (`ShiftedPreset` default and `CondensedPreset`).
  - **CPU linear solver:** No HSL license (`MA27`/`MA57`) is installed on this machine, so per protocol Section 4 all CPU arms (`ipopt_exa`, `madnlp_cpu`, `powermodels_ipopt`) used `MUMPS_seq 5.9.0` (`MUMPS_seq_jll`). CPU wall times depend materially on this choice.
- **Pinned software & artifact hashes (SHA-256):**

| Artifact | SHA-256 | Notes |
|---|---|---|
| `BENCHMARK_PROTOCOL.md` | `2e8c2d9bf35397605204f0bc12644af0a74471196b6bbf29b7a535acb34e80f2` | Unmodified frozen protocol |
| `instances/manifest.json` | `91d6993492eed3b3c3bb0ec2b14b5a0570532184a3c136feed1d89914d31bcc5` | 5,425 canonical instances (`ACTIVSg10k`: 548 gens removed, 12,701 angle limits, 2,462 ratings filled) |
| `julia/env/Manifest.toml` | `cdf7e58a070f5ff7c4f363d6d7f56402d541f81d49ea579fd3a5a5f4d058b15e` | `ExaModels 0.15.0`, `ExaModelsPower 0.4.8`, `MadNLP 0.12.1`, `CuMadNLP 0.12.1`, `NLPModelsIpopt 0.11.4` (`Ipopt 3.14.x` + `MUMPS_seq 5.9.0`) |
| `julia/env_pm/Manifest.toml` | `f8ee40add71eda537d332b3b1d9a8793281c88121be39f9708cfa4429aaf6c7d` | `PowerModels 0.21.7`, `Ipopt 1.17.3`, `JuMP 1.33.0` |
| `arcwake/arcwake_bench` | `95c72a8125e64a492bfce1ba6ea33c31831848b8fc858db7a45c7c6a37eae5b5` | Rebuilt clean on `acopf-bench-v1-freeze` |
| `arcwake/include/dcf_grid/cuda_acopf.cuh` | `77d7622ef8bfb3c7753bdaf5b5b86ffe1902229e73fbddea2e5a0f72be312fd0` | Isolated FP64/FP32 solver with two-sided branch angle limits (`angmin`/`angmax`) |
| `arcwake/include/dcf_grid/acopf_model.hpp` | `66ccd692729f1cd874d9002be7b770332ec225a523098829a26a762f7b32a436` | Isolated model definition |
| `scripts/run_primary.sh` | `e0f27cf4abd0c628f483bdb80776911afc2daa0588d2e29b8234824d632375ad` | Primary driver (`13h 47m 03s`) |
| `scripts/run_optional_with_vram.sh` | `7a61575a4be199b9928c9a6f3431b5ebf3b7c1b5a67c71b3e9dd7919c8827661` | Optional driver with 20 Hz VRAM polling (`5h 32m 21s`; ran outside freeze to keep `HEAD` clean, committed in follow-up) |
| `scripts/measure_vram.py` | `1f0fbedefef26a0895ddfe5979ace57cdd5ed5c4f80a27f1c6ed44718399b00b` | External `nvidia-smi` peak GPU memory logger |
| `scripts/run_madnlp_vram_nopool.sh` | `6cceecdac652b0d43ffbe8595463ee14a3472caf78cba9f2aa11cb6fe2aeef9d` | `JULIA_CUDA_MEMORY_POOL=none` `ACTIVSg10k` VRAM check (`40m 40s`) |

The three driver wrappers above (`run_primary.sh`, `run_optional_with_vram.sh`, `run_madnlp_vram_nopool.sh`) ran outside the frozen tag so that it stayed clean (Section 5, item 1). They are not part of this repository; only their hashes are recorded. The ArcWake binary and headers are proprietary and likewise recorded by hash only.

- **Scoring & verification rules:** Neutral verifier `tools/verify_solutions.py` checks AC power balance, voltage, generator P/Q, thermal (both ends), and branch angle-difference constraints against the canonical MATPOWER files (`tight <= 1e-6` p.u./rad, `loose <= 1e-4`), plus objective agreement within `1e-4` relative to the best verified objective per instance. Throughput is counted solves per second of solver time (median across 3 repeats); `e2e` includes per-instance setup and extraction.

---

## 2. Primary Results (Cold Start, FP64, `tol = 1e-8`, 3 Repeats)

Source artifacts: `results_primary/report_primary.md`, `results_primary/gate_summary.json`.

### 2.1 Verification Gate & Cross-Arm Agreement

- **Total primary solves:** `28,146` across `1,329` unique instances (`240` logical runs, `408` `.verified.jsonl` files).
- **Zero false positives:** **`0` `"reported, not verified"`** and **`0` non-finite solutions** across every arm. **`0` instances unsolved**.
- **Only >2% failure group:** `madnlp_gpu` default (`ShiftedPreset`) stacked `chunk = 64` on `ACTIVSg10k` W2 (`0 / 192`, `0` `"reported, not verified"`) spilled past 32 GB VRAM into PCIe shared memory and hit `MAXIMUM_WALLTIME_EXCEEDED` (`3,600 s`) on all 3 repeats; scored as `0 solves/s`. Every other arm-variant group (`16 / 16`, **`27,954 / 27,954`** solves) passed **`100.00%` at the tight tier (`1e-6`)**.
- **ArcWake `reported < counted` note (`18` of `3,987` solves):** `6` W3 contingency instances (`ACTIVSg2000__W3__0055` and `ACTIVSg500__W3__0016/0103/0130/0140/0143`, each × 3 repeats) terminated at `max_iter = 200` (`reported_success = false`), yet passed the neutral tight verifier with worst constraint violation `2.38e-13` to `1.02e-11` and relative objective gap `1.40e-9` to `4.24e-8` vs `ipopt_exa`. Because ArcWake's batch loop is synchronous, the single `200`-iteration contingency in `ACTIVSg2000` W3 held the `128`-scenario batch open (median `19` iters, p95 `20`, max `200`).
- **Objective precision note:** Across all `27,954` tight-verified primary solves, the maximum relative objective gap to the best verified arm was `4.24e-08` (ArcWake enforces strict unrelaxed bounds, whereas Ipopt/MadNLP apply default `bound_relax_factor = 1e-8`).

| Arm | Mode / Variant | Attempted | Reported OK | Verified (tight) | Reported, not verified | Max violation (all / rep OK) | Max obj gap to best |
|---|---|---:|---:|---:|---:|---:|---:|
| `arcwake` | `fp64` (all seq + batch) | 3,987 | 3,969 | **3,987 (100%)** | **0** | `9.48e-09` | `4.24e-08` |
| `ipopt_exa` | `sequential` | 3,987 | 3,987 | **3,987 (100%)** | **0** | `1.40e-07` | `7.13e-10` |
| `ipopt_exa` | `parallel-8` (W2/W3) | 3,975 | 3,975 | **3,975 (100%)** | **0** | `1.40e-07` | `7.13e-10` |
| `madnlp_cpu` | `sequential` | 3,987 | 3,987 | **3,987 (100%)** | **0** | `1.40e-07` | `7.15e-10` |
| `madnlp_gpu` | `default` sequential | 3,987 | 3,987 | **3,987 (100%)** | **0** | `1.40e-07` | `6.54e-10` |
| `madnlp_gpu` | `condensed` sequential | 3,987 | 3,987 | **3,987 (100%)** | **0** | `1.40e-07` | `6.54e-10` |
| `madnlp_gpu` | `condensed` stacked (W2) | 2,112 | 2,112 | **2,112 (100%)** | **0** | `1.40e-07` | `7.02e-11` |
| `madnlp_gpu` | `default` stacked (W2) | 2,112 | 1,920 | **1,920 (90.9%)** | **0** | `58.29` / `1.35e-07` | `1.92e-10` |
| `powermodels_ipopt` | `sequential` (W1) | 12 | 12 | **12 (100%)** | **0** | `1.40e-07` | `6.10e-11` |

### 2.2 Workload W1 (Base Case, `n = 1`, Sequential)

| Case | Arm | Variant | Counted (tight) | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Median s/solve | Rep, not ver | Max viol |
|---|---|---|---:|---:|---|---:|---:|---:|---:|
| **ACTIVSg200** | `arcwake` | `fp64` | 1/1 | **44.66** | 35.2–51.6 | 43.67 | 0.0224 | 0 | `3.37e-11` |
| | `madnlp_cpu` | `tol1e-08` | 1/1 | 28.85 | 28.1–29.8 | 27.68 | 0.0347 | 0 | `1.34e-08` |
| | `ipopt_exa` | `tol1e-08` | 1/1 | 22.93 | 22.7–23.0 | 22.17 | 0.0436 | 0 | `1.34e-08` |
| | `powermodels_ipopt` | `tol1e-08` | 1/1 | 8.777 | 8.29–9.14 | 8.170 | 0.114 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `condensed` | 1/1 | 2.340 | 2.30–2.46 | 2.284 | 0.427 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `default` | 1/1 | 1.795 | 1.42–2.72 | 1.745 | 0.557 | 0 | `1.34e-08` |
| **ACTIVSg500** | `arcwake` | `fp64` | 1/1 | **37.02** | 33.5–37.3 | 35.66 | 0.0270 | 0 | `2.44e-11` |
| | `madnlp_cpu` | `tol1e-08` | 1/1 | 5.862 | 5.78–5.92 | 5.804 | 0.171 | 0 | `8.88e-08` |
| | `ipopt_exa` | `tol1e-08` | 1/1 | 4.918 | 4.61–4.92 | 4.880 | 0.203 | 0 | `8.88e-08` |
| | `powermodels_ipopt` | `tol1e-08` | 1/1 | 2.610 | 2.51–2.63 | 2.475 | 0.383 | 0 | `8.88e-08` |
| | `madnlp_gpu` | `condensed` | 1/1 | 1.642 | 1.22–1.75 | 1.600 | 0.609 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `default` | 1/1 | 1.497 | 1.17–1.70 | 1.481 | 0.668 | 0 | `8.89e-08` |
| **ACTIVSg2000** | `arcwake` | `fp64` | 1/1 | **4.272** | 4.26–4.33 | 4.181 | 0.234 | 0 | `8.73e-11` |
| | `madnlp_gpu` | `condensed` | 1/1 | 1.333 | 1.19–1.45 | 1.302 | 0.750 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `default` | 1/1 | 1.046 | 0.912–1.08 | 1.001 | 0.956 | 0 | `1.35e-07` |
| | `madnlp_cpu` | `tol1e-08` | 1/1 | 0.7180 | 0.717–0.719 | 0.7143 | 1.39 | 0 | `1.35e-07` |
| | `ipopt_exa` | `tol1e-08` | 1/1 | 0.5257 | 0.512–0.532 | 0.5241 | 1.90 | 0 | `1.35e-07` |
| | `powermodels_ipopt` | `tol1e-08` | 1/1 | 0.2018 | 0.196–0.208 | 0.1979 | 4.96 | 0 | `1.35e-07` |
| **ACTIVSg10k** | `arcwake` | `fp64` | 1/1 | **1.993** | 1.98–2.01 | 1.907 | 0.502 | 0 | `7.59e-10` |
| | `madnlp_gpu` | `default` | 1/1 | 0.3282 | 0.292–0.332 | 0.3211 | 3.05 | 0 | `1.40e-07` |
| | `madnlp_gpu` | `condensed` | 1/1 | 0.1315 | 0.128–0.267 | 0.1221 | 7.61 | 0 | `1.40e-07` |
| | `madnlp_cpu` | `tol1e-08` | 1/1 | 0.05841 | 0.0580–0.0593 | 0.05832 | 17.1 | 0 | `1.40e-07` |
| | `ipopt_exa` | `tol1e-08` | 1/1 | 0.03839 | 0.0383–0.0393 | 0.03807 | 26.1 | 0 | `1.40e-07` |
| | `powermodels_ipopt` | `tol1e-08` | 1/1 | 0.01319 | 0.0129–0.0137 | 0.01300 | 75.8 | 0 | `1.40e-07` |

### 2.3 Workload W2 (Load Scenarios, Fixed Topology)

| Case (`n`) | Arm | Mode / Variant | Counted (tight) | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Rep, not ver | Max viol |
|---|---|---|---:|---:|---|---:|---:|---:|
| **ACTIVSg200** (`256`) | `arcwake` | batch `b256` | 256/256 | **6,076** | 5,610–6,960 | 1,061 | 0 | `1.94e-09` |
| | `ipopt_exa` | `parallel-8` | 256/256 | 126.5 | 124–127 | 126.5 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `condensed-stack256` | 256/256 | 76.84 | 74.1–80.2 | 71.92 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `default-stack256` | 256/256 | 53.46 | 51.9–56.5 | 50.65 | 0 | `1.34e-08` |
| | `madnlp_cpu` | `sequential` | 256/256 | 32.19 | 31.5–32.5 | 31.40 | 0 | `1.34e-08` |
| | `ipopt_exa` | `sequential` | 256/256 | 26.85 | 26.6–27.0 | 26.26 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `condensed` seq | 256/256 | 2.726 | 2.46–2.87 | 2.614 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `default` seq | 256/256 | 2.506 | 2.47–2.68 | 2.416 | 0 | `1.34e-08` |
| **ACTIVSg500** (`256`) | `arcwake` | batch `b256` | 256/256 | **684.7** | 666–696 | 292.3 | 0 | `5.16e-09` |
| | `madnlp_gpu` | `condensed-stack256` | 256/256 | 34.46 | 31.9–38.7 | 33.06 | 0 | `8.89e-08` |
| | `ipopt_exa` | `parallel-8` | 256/256 | 30.31 | 28.8–30.4 | 30.31 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `default-stack256` | 256/256 | 19.34 | 19.1–19.5 | 18.71 | 0 | `8.88e-08` |
| | `madnlp_cpu` | `sequential` | 256/256 | 5.845 | 5.84–5.91 | 5.786 | 0 | `8.89e-08` |
| | `ipopt_exa` | `sequential` | 256/256 | 4.963 | 4.92–4.97 | 4.922 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `default` seq | 256/256 | 1.556 | 1.55–1.64 | 1.516 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `condensed` seq | 256/256 | 1.537 | 1.46–1.56 | 1.497 | 0 | `8.89e-08` |
| **ACTIVSg2000** (`128`) | `arcwake` | batch `b128` | 128/128 | **332.9** | 325–340 | 85.85 | 0 | `8.86e-09` |
| | `madnlp_gpu` | `condensed-stack128` | 128/128 | 5.302 | 5.21–5.34 | 4.982 | 0 | `1.35e-07` |
| | `ipopt_exa` | `parallel-8` | 128/128 | 2.637 | 2.58–2.67 | 2.637 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `default-stack128` | 128/128 | 2.241 | 2.24–2.24 | 2.210 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `condensed` seq | 128/128 | 1.158 | 1.14–1.19 | 1.129 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `default` seq | 128/128 | 1.000 | 0.982–1.01 | 0.9783 | 0 | `1.35e-07` |
| | `madnlp_cpu` | `sequential` | 128/128 | 0.7739 | 0.772–0.779 | 0.7716 | 0 | `1.35e-07` |
| | `ipopt_exa` | `sequential` | 128/128 | 0.5804 | 0.580–0.585 | 0.5791 | 0 | `1.35e-07` |
| **ACTIVSg10k** (`64`) | `arcwake` | batch `b64` | 64/64 | **47.99** | 47.4–48.3 | 16.91 | 0 | `5.55e-09` |
| | `madnlp_gpu` | `condensed-stack64` | 64/64 | 0.6660 | 0.640–0.692 | 0.6299 | 0 | `1.40e-07` |
| | `madnlp_gpu` | `condensed` seq | 64/64 | 0.3919 | 0.370–0.404 | 0.3842 | 0 | `1.40e-07` |
| | `madnlp_gpu` | `default` seq | 64/64 | 0.3271 | 0.312–0.333 | 0.3225 | 0 | `1.40e-07` |
| | `ipopt_exa` | `parallel-8` | 64/64 | 0.1170 | 0.116–0.118 | 0.1170 | 0 | `1.40e-07` |
| | `madnlp_cpu` | `sequential` | 64/64 | 0.06051 | 0.0597–0.0663 | 0.06034 | 0 | `1.40e-07` |
| | `ipopt_exa` | `sequential` | 64/64 | 0.03456 | 0.0339–0.0348 | 0.03447 | 0 | `1.40e-07` |
| | `madnlp_gpu` | `default-stack64` | 0/64 | **0** | 0–0 (timeout) | 0 | 0 | `52.7` (timeout) |

### 2.4 Workload W3 (N-1 Line Contingencies)

| Case (`n`) | Arm | Mode / Variant | Reported / Counted | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Rep, not ver | Max viol |
|---|---|---|---:|---:|---|---:|---:|---:|
| **ACTIVSg200** (`173`) | `arcwake` | batch `b173` | 173 / 173 | **4,729** | 4,180–4,880 | 1,029 | 0 | `2.74e-09` |
| | `ipopt_exa` | `parallel-8` | 173 / 173 | 107.5 | 58.6–108 | 107.5 | 0 | `1.34e-08` |
| | `madnlp_cpu` | `sequential` | 173 / 173 | 30.02 | 29.8–30.5 | 29.28 | 0 | `1.34e-08` |
| | `ipopt_exa` | `sequential` | 173 / 173 | 25.03 | 24.9–25.2 | 24.51 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `condensed` seq | 173 / 173 | 2.659 | 2.48–2.73 | 2.554 | 0 | `1.34e-08` |
| | `madnlp_gpu` | `default` seq | 173 / 173 | 2.183 | 2.13–2.27 | 2.116 | 0 | `1.34e-08` |
| **ACTIVSg500** (`256`) | `arcwake` | batch `b256` | 251 / 256 | **335.4** | 321–340 | 221.3 | 0 | `9.48e-09` |
| | `ipopt_exa` | `parallel-8` | 256 / 256 | 29.52 | 25.7–30.4 | 29.52 | 0 | `8.89e-08` |
| | `madnlp_cpu` | `sequential` | 256 / 256 | 5.812 | 5.81–5.84 | 5.758 | 0 | `8.89e-08` |
| | `ipopt_exa` | `sequential` | 256 / 256 | 4.918 | 4.92–4.92 | 4.876 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `default` seq | 256 / 256 | 1.639 | 1.53–1.70 | 1.596 | 0 | `8.89e-08` |
| | `madnlp_gpu` | `condensed` seq | 256 / 256 | 1.503 | 1.47–1.54 | 1.463 | 0 | `8.89e-08` |
| **ACTIVSg2000** (`128`) | `arcwake` | batch `b128` | 127 / 128 | **40.59** | 40.5–40.8 | 31.77 | 0 | `9.34e-09` |
| | `ipopt_exa` | `parallel-8` | 128 / 128 | 2.372 | 2.31–2.38 | 2.372 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `condensed` seq | 128 / 128 | 1.185 | 1.12–1.24 | 1.155 | 0 | `1.35e-07` |
| | `madnlp_gpu` | `default` seq | 128 / 128 | 1.028 | 0.996–1.04 | 1.005 | 0 | `1.35e-07` |
| | `madnlp_cpu` | `sequential` | 128 / 128 | 0.7049 | 0.703–0.708 | 0.7029 | 0 | `1.35e-07` |
| | `ipopt_exa` | `sequential` | 128 / 128 | 0.5313 | 0.526–0.538 | 0.5302 | 0 | `1.35e-07` |
| **ACTIVSg10k** (`64`) | `arcwake` | batch `b64` | 64 / 64 | **65.16** | 64.1–65.4 | 22.10 | 0 | `2.91e-09` |
| | `madnlp_gpu` | `default` seq | 64 / 64 | 0.3180 | 0.316–0.331 | 0.3135 | 0 | `1.40e-07` |
| | `madnlp_gpu` | `condensed` seq | 64 / 64 | 0.2428 | 0.241–0.264 | 0.2398 | 0 | `1.40e-07` |
| | `ipopt_exa` | `parallel-8` | 64 / 64 | 0.1201 | 0.118–0.122 | 0.1201 | 0 | `1.40e-07` |
| | `madnlp_cpu` | `sequential` | 64 / 64 | 0.05846 | 0.0576–0.0652 | 0.05838 | 0 | `1.40e-07` |
| | `ipopt_exa` | `sequential` | 64 / 64 | 0.03072 | 0.0306–0.0312 | 0.03065 | 0 | `1.40e-07` |

*(Why ArcWake is 35.8% faster on `ACTIVSg10k` W3 than W2: under synchronous batch termination, batch runtime scales with the slowest instance's iteration count. On `ACTIVSg10k`, W3's single-line outages converged in `med = 24, p95 = 25, max = 26` iterations across all 3 repeats vs. `med = 25, p95 = 30, max = 36` iterations for W2's system-wide load perturbations — a `36 / 26 = 1.38×` iteration ratio matching the `65.16 / 47.99 = 1.36×` throughput ratio.)*

### 2.5 Primary Summary: ArcWake Lead Over Best Open-Source Arm (Solver / End-to-End)

| Case | W1 | W2 | W3 |
|---|---:|---:|---:|
| **ACTIVSg200** | `1.55×` / `1.58×` (`madnlp_cpu`) | `48.03×` / `8.39×` (`ipopt_exa` p8) | `43.99×` / `9.57×` (`ipopt_exa` p8) |
| **ACTIVSg500** | `6.32×` / `6.14×` (`madnlp_cpu`) | `19.87×` / `8.84×` (`madnlp_gpu` cond-stack) | `11.36×` / `7.50×` (`ipopt_exa` p8) |
| **ACTIVSg2000** | `3.20×` / `3.21×` (`madnlp_gpu` cond) | `62.79×` / `17.23×` (`madnlp_gpu` cond-stack) | `17.11×` / `13.39×` (`ipopt_exa` p8) |
| **ACTIVSg10k** | `6.07×` / `5.94×` (`madnlp_gpu` def) | **`72.06×`** / **`26.85×`** (`madnlp_gpu` cond-stack) | **`204.91×`** / **`70.49×`** (`madnlp_gpu` def) |

### 2.6 Two Further W2 Ratios on `ACTIVSg10k` (Computed After the Runs)

The pre-registered comparison is Section 2.5. Two further ratios use the chunk-size sweep in Table D (Section 4.5), and both were computed after the runs:

- **Against MadNLP's best reliable stacking size.** The fastest stacked chunk that completed in all three repeats is condensed chunk `16` (`0.8007` solves/s solver, `0.7808` end to end). ArcWake's lead over it is **`59.9×`** in solver time and **`21.7×`** end to end.
- **Counting failed runs.** Condensed chunk `64` ran six times: three primary runs and three Table D runs, one of which stalled at the `900 s` cap. Together they counted `320` solves in about `1,549 s` of solver time, or `0.207` solves/s. ArcWake's lead over that pooled figure is about **`232×`**. The time a failed run spends before its cap is a real cost to anyone using that configuration, so the pooled figure is the fairer measure of chunk `64`, and chunk `16` is the fairer measure of MadNLP at its best on this card.

---

## 3. Protocol Section 8 Predictions Scored

Copied verbatim from `BENCHMARK_PROTOCOL.md` Section 8 (frozen 15 December 2026 before any arm ran) and scored against the Primary Table. **Score: 4 held of 8, one of them in part.**

| # | Quantity | Proposer's prediction | Result | Held? |
|---|---|---|---|---|
| 1 | ArcWake, ACTIVSg10k, W2, counted solves/s | 5 to 45 | **47.99** (range 47.4–48.3; e2e 16.91) | **No** (above the range, +6.6% above 45) |
| 2 | `madnlp_gpu` one at a time, ACTIVSg10k, W2, counted solves/s | 0.08 to 0.5 | **0.3271** default (0.312–0.333); **0.3919** condensed (0.370–0.404) | **Yes** |
| 3 | `madnlp_gpu` stacked, ACTIVSg10k, W2, counted solves/s | 0.5 to 3, or exactly 0 because the chunk does not converge (about one chance in four) | **0** default `stack64` (VRAM spill → 3,600 s timeout); **0.6660** condensed `stack64` (0.640–0.692) | **Yes, in part** (condensed is in range; the default's `0` came from exceeding GPU memory, not from the non-convergence the prediction described) |
| 4a | `ipopt_exa` side by side on 8 cores with MUMPS, ACTIVSg10k, W2, counted solves/s | 0.25 to 1 | **0.1170** (0.116–0.118; 3.39× over 1-core 0.03456) | **No** (below the range; ~2.1× below 0.25) |
| 4b | Row 4a against row 2 | Row 4a is at least as high | **0.1170 vs 0.3271 / 0.3919** (`madnlp_gpu` seq is 2.80×–3.35× faster) | **No** |
| 5a | Smallest case on which ArcWake's W2 lead over the best open-source arm exceeds 2× | ACTIVSg200, so the lead exceeds 2× on every case | **ACTIVSg200** (solver lead 48.0×, 19.9×, 62.8×, 72.1×; e2e lead 8.4×, 8.8×, 17.2×, 26.9×) | **Yes** |
| 5b | ArcWake's lead on W3 against its lead on W2, per case | Smaller on W3 for every case | 200: `48.0× → 44.0×`; 500: `19.9× → 11.4×`; 2000: `62.8× → 17.1×`; **10k: `72.1× → 204.9×`** | **No** (larger on 10k; stacked MadNLP cannot run on W3) |
| 6 | Share of ArcWake's reported successes that verify at the tight tier | 90% or more | **100.00%** (`3,969 / 3,969` reported OK; `3,987 / 3,987` attempted) | **Yes** |

---

## 4. Optional Results (Reported Separately, Never Mixed into Primary)

All four optional tables ran on the same frozen build (`27d7f4d5`) with 20 Hz GPU VRAM monitoring (`nvidia-smi --query-gpu=memory.used`) on the 32 GB RTX 5090 (`31.84 GiB` total; idle desktop baseline `2.00–2.18 GiB`). Both **peak total GiB** and **delta above baseline (GiB)** are reported as medians across 3 repeats.

- **Optional verification totals (`57,408` solves):** `0` non-finite solutions, `0` `"reported, not verified"` at the loose tier (`0` at the tight tier across Tables A, B, and D).

### 4.1 Memory-Efficiency Summary (`ACTIVSg10k`, 32 GB Card, Cold FP64, `tol = 1e-8`)

> On one 32 GB card (~2.1–2.2 GiB idle baseline), **ArcWake** solves **256** cases of the 10,000-bus network in one FP64 batch using **8.19 GiB total (6.02 GiB above baseline)** at **101.2 solves/s**, and scales to **1,024** cases in one batch (`3/3` repeats verified) using **24.72 GiB total (22.54 GiB above baseline)** at **132.4 solves/s** (~22 MiB/instance). Under a `3/3`-repeat stability gate, **MadNLP's maximum stable stacked batch on `ACTIVSg10k` is 32 for both presets** (`32×` smaller than ArcWake's `1,024`): default `ShiftedPreset` fits at most **32** (**20.24 GiB total / 18.22 GiB delta**, **0.266 solves/s**; peaks at **0.340 solves/s** at chunk 4; chunk 64 spills VRAM and times out at 3,600 s), while `CondensedPreset` peaks at **0.801 solves/s** at chunk 16 (**18.83 GiB total / 16.65 GiB delta**) and runs `3/3` stably up to chunk 32 (**21.52 GiB total / 19.53 GiB delta**, **0.698 solves/s**). `CondensedPreset` chunk **64** fits in VRAM (**25.37 GiB total / 23.25 GiB delta**) but is **numerically unstable** (`2/3` converged under a 900 s cap; median **0.243 solves/s**, pooled **0.102 solves/s**, PAR-2 **0.059 solves/s**; `5/6` combined across primary + Table D).

### 4.2 Table A: ArcWake `W2x` Batch Scaling (Cold Start, FP64, `tol = 1e-8`, `n = 1,024`, 3 Repeats)

Source: `results_opt_w2x/report_w2x.md`, `results_opt_w2x/gpu_vram.ndjson` (`39,936 / 39,936` tight-verified, `0` `"reported, not verified"`).

| Case | Batch | Reported / Counted (tight) | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Max viol | Peak VRAM total (GiB) | Peak VRAM delta (GiB) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| **ACTIVSg200** | 64 | 1024 / 1024 | 2,091 | 2,070–2,130 | 933.5 | `2.45e-09` | 2.69 | 0.51 |
| | 256 | 1024 / 1024 | 6,320 | 5,980–6,600 | 1,347 | `2.45e-09` | 2.77 | 0.59 |
| | 1,024 | 1024 / 1024 | **11,240** | 10,900–11,900 | 1,482 | `2.45e-09` | 3.07 | 0.90 |
| **ACTIVSg500** | 64 | 1022 / 1024 | 193.0 | 192–199 | 153.0 | `9.97e-09` | 2.73 | 0.55 |
| | 256 | 1022 / 1024 | 452.7 | 450–464 | 280.1 | `9.97e-09` | 2.91 | 0.74 |
| | 1,024 | 1022 / 1024 | **1,053** | 1,030–1,060 | 432.4 | `9.97e-09` | 3.60 | 1.43 |
| **ACTIVSg2000** | 64 | 1024 / 1024 | 200.2 | 200–201 | 85.89 | `9.98e-09` | 3.04 | 0.86 |
| | 256 | 1024 / 1024 | 523.6 | 492–530 | 118.1 | `9.98e-09` | 4.08 | 1.91 |
| | 1,024 | 1024 / 1024 | **669.6** | 631–674 | 122.5 | `9.98e-09` | 8.30 | 6.13 |
| **ACTIVSg10k** | 64 | 1024 / 1024 | 50.93 | 49.9–51.0 | 20.57 | `9.94e-09` | **4.09** | **1.92** |
| | 256 | 1024 / 1024 | 101.2 | 100–102 | 25.52 | `9.94e-09` | **8.19** | **6.02** |
| | 512 | 1024 / 1024 | 124.1 | 122–127 | 26.74 | `9.94e-09` | **13.71** | **11.54** |
| | 1,024 | 1024 / 1024 | **132.4** | 120–141 | 26.80 | `9.94e-09` | **24.72** | **22.54** |

*(On `ACTIVSg500`, `ACTIVSg500__W2x__0262` and `ACTIVSg500__W2x__0309` hit `max_iter = 200` with `reported_success = false`, yet verified at tight tier with worst residuals `1.71e-12` and `2.18e-11`.)*

### 4.3 Table B: ArcWake Warm-Start + FP32 Screening (`--start base --fp32 --fp64-retry --tol 1e-6`, 3 Repeats)

Source: `results_opt_warm_fp32/report_warm_fp32.md`, `results_opt_warm_fp32/gpu_vram.ndjson` (`5,184 / 5,184` tight-verified, `0` `"reported, not verified"`).

| Case | Workload | Batch (`n`) | Counted (tight) | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Max viol | Peak VRAM total (GiB) | Peak VRAM delta (GiB) |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| **ACTIVSg200** | W2 | 256 (256) | 256 / 256 | **7,972** | 7,210–8,010 | 1,380 | `6.33e-08` | 2.76 | 0.59 |
| **ACTIVSg500** | W2 | 256 (256) | 256 / 256 | **1,432** | 1,410–1,520 | 490.0 | `4.62e-07` | 2.91 | 0.74 |
| **ACTIVSg2000** | W2 | 128 (128) | 128 / 128 | **395.7** | 391–396 | 109.9 | `9.01e-07` | 3.38 | 1.21 |
| **ACTIVSg10k** | W2 | 64 (64) | 64 / 64 | **81.41** | 77.2–81.5 | 24.02 | `2.17e-07` | 4.09 | 1.92 |
| **ACTIVSg10k** | W2x | 256 (1024) | 1024 / 1024 | **142.2** | 142–146 | 27.61 | `5.24e-07` | 8.19 | 6.02 |

### 4.4 Table C: Declared Loose Tolerance (`W2`, Cold Start, FP64, 3 Repeats)

Declared tolerances: ArcWake `tol = 1e-6`; open-source arms `tol = 1e-5`. Source: `results_opt_loose/report_loose.md`, `results_opt_loose/gpu_vram.ndjson`. All `10,560 / 10,560` solves verified at the loose tier (`1e-4`, `0` `"reported, not verified"` at loose). ArcWake passed `100%` (`2,112 / 2,112`) at the tight tier (`1e-6`) as well; open-source arms at `tol = 1e-5` had `1,955` solves land between `1e-6` and `5.00e-6`.

| Case (`n`) | Arm | Variant | Counted (tight / loose) | Solves/s (loose) | Solves/s (tight) | Solves/s (e2e) | Max viol | Peak VRAM total / delta (GiB) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **ACTIVSg200** (`256`) | `arcwake` | `b256 tol1e-06` | 256 / 256 | **6,498** | **6,498** | 1,325 | `1.86e-07` | 2.76 / 0.59 |
| | `ipopt_exa` | `p8 tol1e-05` | 232 / 256 | 142.5 | 129.2 | 129.2 | `1.45e-06` | CPU |
| | `madnlp_cpu` | `seq tol1e-05` | 217 / 256 | 45.69 | 38.73 | 37.35 | `1.45e-06` | CPU |
| | `madnlp_gpu` | `def tol1e-05` | 121 / 256 | 3.085 | 1.458 | 1.389 | `2.56e-06` | 2.85 / 0.67 |
| | `madnlp_gpu` | `cond tol1e-05` | 161 / 256 | 2.922 | 1.837 | 1.751 | `2.28e-06` | 2.84 / 0.66 |
| **ACTIVSg500** (`256`) | `arcwake` | `b256 tol1e-06` | 256 / 256 | **1,482** | **1,482** | 491.4 | `8.00e-07` | 2.91 / 0.74 |
| | `ipopt_exa` | `p8 tol1e-05` | 254 / 256 | 32.21 | 31.96 | 31.96 | `1.65e-06` | CPU |
| | `madnlp_cpu` | `seq tol1e-05` | 199 / 256 | 7.294 | 5.670 | 5.605 | `3.84e-06` | CPU |
| | `madnlp_gpu` | `cond tol1e-05` | 197 / 256 | 1.812 | 1.395 | 1.346 | `3.75e-06` | 2.91 / 0.74 |
| | `madnlp_gpu` | `def tol1e-05` | 228 / 256 | 1.777 | 1.583 | 1.536 | `2.65e-06` | 2.91 / 0.73 |
| **ACTIVSg2000** (`128`) | `arcwake` | `b128 tol1e-06` | 128 / 128 | **367.9** | **367.9** | 107.0 | `8.28e-07` | 3.39 / 1.21 |
| | `ipopt_exa` | `p8 tol1e-05` | 128 / 128 | 2.905 | 2.905 | 2.905 | `7.48e-07` | CPU |
| | `madnlp_gpu` | `cond tol1e-05` | 63 / 128 | 1.273 | 0.6263 | 0.6044 | `4.60e-06` | 3.28 / 1.11 |
| | `madnlp_gpu` | `def tol1e-05` | 91 / 128 | 1.140 | 0.8103 | 0.7878 | `4.95e-06` | 3.49 / 1.31 |
| | `madnlp_cpu` | `seq tol1e-05` | 41 / 128 | 0.9619 | 0.3081 | 0.3069 | `5.00e-06` | CPU |
| **ACTIVSg10k** (`64`) | `arcwake` | `b64 tol1e-06` | 64 / 64 | **49.53** | **49.53** | 19.60 | `2.04e-07` | 4.09 / 1.92 |
| | `madnlp_gpu` | `def tol1e-05` | 56 / 64 | 0.3391 | 0.2967 | 0.2919 | `1.54e-06` | 5.88 / 3.71 |
| | `madnlp_gpu` | `cond tol1e-05` | 52 / 64 | 0.2246 | 0.1825 | 0.1796 | `3.52e-06` | 6.91 / 4.75 |
| | `ipopt_exa` | `p8 tol1e-05` | 63 / 64 | 0.1207 | 0.1188 | 0.1188 | `1.35e-06` | CPU |
| | `madnlp_cpu` | `seq tol1e-05` | 62 / 64 | 0.07353 | 0.07124 | 0.07085 | `1.36e-06` | CPU |

### 4.5 Table D: MadNLP GPU Stacked Chunk-Capacity Sweep on `ACTIVSg10k` (`W2`, `n = 64`, Cold FP64, `tol = 1e-8`, `--max-wall 900`, 3 Repeats)

Source: `results_opt_stacked_10k/report_stacked_10k.md`, `results_opt_stacked_10k/gpu_vram.ndjson`.

| Preset | Chunk | Counted (tight) | Solves/s (tight) | Range (3 rep) | Solves/s (e2e) | Max viol | Peak VRAM total (GiB) | Peak VRAM delta (GiB) |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| **default (`ShiftedPreset`)** | 4 | 64 / 64 | **0.3404** | 0.317–0.356 | 0.3387 | `1.40e-07` | 17.13 | 15.02 |
| | 8 | 64 / 64 | 0.2528 | 0.247–0.254 | 0.2518 | `1.40e-07` | 18.38 | 16.33 |
| | 16 | 64 / 64 | 0.3172 | 0.261–0.327 | 0.3139 | `1.40e-07` | 18.88 | 16.79 |
| | 32 | 64 / 64 | 0.2663 | 0.266–0.284 | 0.2638 | `1.40e-07` | **20.24** | **18.22** |
| | *(64, primary)* | *(0 / 64)* | *(0)* | *(timeout 3,600 s)* | *(0)* | *(52.7)* | *(>31.5, spill)* | *(>29.5)* |
| **condensed (`CondensedPreset`)** | 4 | 64 / 64 | 0.7447 | 0.629–0.769 | 0.7365 | `1.40e-07` | 18.04 | 15.83 |
| | 8 | 64 / 64 | 0.6936 | 0.597–0.751 | 0.6868 | `1.40e-07` | 18.18 | 16.12 |
| | 16 | 64 / 64 | **0.8007** | 0.801–0.854 | 0.7808 | `1.40e-07` | **18.83** | **16.65** |
| | 32 | 64 / 64 | 0.6977 | 0.639–0.709 | 0.6785 | `1.40e-07` | 21.52 | 19.53 |
| | 64* *(unstable)* | 64 / 64 (2/3 rep) | 0.2428 *(pooled: **0.102**; PAR-2: **0.059**)* | 0–0.663 | 0.2397 | `1.40e-07` | **25.37** | **23.25** |

*\*`condensed-stack64` instability & penalized throughput:* Peak VRAM stayed at `25.27–25.51 GiB` (no VRAM spill), so the `r1` failure is numerical rather than memory exhaustion: `r0` took `377` iters (`263.58 s`), `r1` stalled at `2,050` iters (`900.41 s`, `MAXIMUM_WALLTIME_EXCEEDED`, `0/64`), and `r2` converged in `142` iters (`96.46 s`, matching the primary run's `139–142` iters / `92.5–99.9 s`). The protocol median (`0.2428 solves/s`) does not penalize the `r1` timeout; penalizing all 3 repeats gives **pooled throughput** `128 / (263.58 + 900.41 + 96.46 s) = 0.1016 solves/s` (`0.102`) and **PAR-2 throughput** (billing the `900 s` cap timeout at `2× = 1,800 s`) `128 / 2,160.04 s = 0.0593 solves/s` (`0.059`). Under a `3/3` stability gate, max stable stacked chunk is `32` for both `ShiftedPreset` and `CondensedPreset`.

### 4.6 Pool-Disabled VRAM Check (`JULIA_CUDA_MEMORY_POOL=none`, `ACTIVSg10k`, `r0`)

To test whether the `15–18 GiB` stacked VRAM floor in Table D was caused by `CUDA.jl`'s default stream-ordered memory pool (`MEMPOOL_ATTR_RELEASE_THRESHOLD = typemax(UInt64)`), we reran `ACTIVSg10k` (`W1` sequential + `W2` stacked `4/8/16/32/64`) with `JULIA_CUDA_MEMORY_POOL=none` (verified `CUDA.CUDACore.pool_create() == nothing` in log). Source: `results_opt_vram_nopool/report_vram_nopool.md`, `results_opt_vram_nopool/gpu_vram.ndjson`.

| Preset | Mode / Chunk | Counted (tight) | Solves/s (tight) | Peak VRAM total (GiB) | Peak VRAM delta (GiB) | Pool-ON delta (Table C/D) |
|---|---|---:|---:|---:|---:|---:|
| **default (`ShiftedPreset`)** | `seq` (`W1`, `n=1`) | 1 / 1 | 0.2620 | 5.84 | **4.62** | 3.71 |
| | `stack 4` | 64 / 64 | 0.3453 | 20.88 | **19.57** | 15.02 |
| | `stack 8` | 64 / 64 | 0.2662 | 21.20 | **19.87** | 16.33 |
| | `stack 16` | 64 / 64 | 0.3334 | 22.14 | **20.59** | 16.79 |
| | `stack 32` | 64 / 64 | 0.2769 | 23.45 | **21.92** | 18.22 |
| | `stack 64` (300 s cap) | 0 / 64 | **0** (timeout) | **31.31** | **31.06** *(spill)* | >29.5 *(spill)* |
| **condensed (`CondensedPreset`)** | `seq` (`W1`, `n=1`) | 1 / 1 | 0.2792 | 6.63 | **5.30** | 4.75 |
| | `stack 4` | 64 / 64 | 0.6962 | 22.98 | **21.66** | 15.83 |
| | `stack 8` | 64 / 64 | 0.7659 | 27.27 | **25.65** | 16.12 |
| | `stack 16` | 64 / 64 | 0.8332 | 27.06 | **25.56** | 16.65 |
| | `stack 32` | 64 / 64 | 0.4118 | 27.14 | **25.62** | 19.53 |
| | `stack 64` | 64 / 64 | 0.5891 | **31.35** | **29.80** | 23.25 |

**Finding:** Disabling `CUDA.jl`'s stream-ordered pool **increased** peak VRAM across every stacked chunk (`+3.5` to `+9.5 GiB` above pool-ON) because `CuArray` temporaries wait for Julia's GC finalizers instead of being reused in-pool, and `default stack64` still spilled past 32 GB and timed out (`0/64`). Thus the `15–22 GiB` stacked floor on `ACTIVSg10k` is not an artifact of `CUDA.jl` pool retention; it is the live GPU memory footprint of `ExaModelsPower` `mpopf_model` + `cuDSS` + Julia GC heap during stacked solves.

---

## 5. Deviations & Procedural Notes

1. **Pre-optional VRAM & chunk-sweep additions:** Before starting the optional tables, peak GPU VRAM logging (`measure_vram.py`), `ACTIVSg10k` batch `512` in Table A, and the `ACTIVSg10k` stacked chunk sweep (Table D) were declared and executed via an external wrapper so `git HEAD` stayed cleanly pinned at `acopf-bench-v1-freeze` (`27d7f4d5`).
2. **VRAM metric fallback:** `nvidia-smi --query-compute-apps=used_gpu_memory` returned `0 MiB` on driver `610.88`; GPU memory figures therefore use `nvidia-smi --query-gpu=memory.used` (total card memory minus pre-launch idle baseline `2.00–2.18 GiB`).
3. **One aborted optional launch:** The first launch of `run_optional_with_vram.sh` was stopped during `r0` after ~2 min, its partial `results_opt_w2x/` output was deleted, and all four optional tables were run cleanly from scratch in a single uninterrupted session.
