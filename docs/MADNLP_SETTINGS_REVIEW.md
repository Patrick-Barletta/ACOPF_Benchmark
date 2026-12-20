# MadNLP / CuMadNLP Benchmark Configuration for Maintainer Review (`acopf-bench-v1`)

Before submitting the `acopf-bench-v1` benchmark report, this note documents the exact package versions, model construction, solver options, presets, and observed behavior for `MadNLP.jl` / `CuMadNLP.jl` + `ExaModelsPower.jl` so maintainers can flag any non-optimal or unintended settings.

---

## 1. Software & Hardware Stack

- **Julia:** `1.12.4`
- **Pinned packages (`julia/env/Manifest.toml`, `sha256: cdf7e58a...`):**
  - `ExaModels v0.15.0`
  - `ExaModelsPower v0.4.8` (`ExaPowerIO v0.3.5`)
  - `MadNLP v0.12.1`
  - `CuMadNLP v0.12.1`
  - `CUDA v6.6.0` (artifact CUDA runtime `13.5.0`, driver API `13.3.0`)
  - `CUDSS v1.1.0` (`CuMadNLP.CUDSS 1.0.0`)
  - `NLPModelsIpopt v0.11.4` (`Ipopt_jll 300.1400.2001+0`, `MUMPS_seq_jll 500.900.200+0`)
- **Hardware:** `NVIDIA GeForce RTX 5090` (`sm_120`, `32,607 MiB` VRAM, driver `610.88`), `AMD Ryzen 7 9800X3D` (`8` cores / `16` threads).
- **CPU linear solver note:** No HSL license (`MA27`/`MA57`) is installed on this host, so CPU arms used `MUMPS_seq 5.9.0`.

---

## 2. Exact Model & Solver Invocations

All canonical MATPOWER files (`ACTIVSg200`, `ACTIVSg500`, `ACTIVSg2000`, `ACTIVSg10k`) have explicit `±60°` angle limits, filled ratings, and cold start (`Vm=1, Va=0, Pg=Qg=0`). One uncounted warm-up solve precedes every timed run to exclude JIT compilation and CUDA initialization.

### 2.1 Sequential (One Instance at a Time, `julia/run_exa.jl`)

```julia
model, vars, cons = ac_opf_model(
    path; backend = CUDABackend(), form = Polar(), T = Float64, start = (;)
)
# Default preset (ShiftedPreset on GPU)
result = madnlp(model; tol = 1e-8, print_level = MadNLPCore.ERROR, max_wall_time = 900.0)
# Condensed preset
result = madnlp(model; tol = 1e-8, print_level = MadNLPCore.ERROR, max_wall_time = 900.0,
                preset = MadNLPCore.CondensedPreset)
```
*(CPU arm `madnlp_cpu` uses `backend = nothing` and default MUMPS linear solver.)*

### 2.2 Stacked Multi-Scenario W2 (`julia/run_exa_stacked.jl`)

To give `CuMadNLP` GPU-scale concurrency across `K` load scenarios (same topology, different `Pd`/`Qd`), scenarios are stacked into one multi-period ExaModelsPower NLP with non-binding ramps:

```julia
model, vars, cons = mpopf_model(
    base_file, "", "";
    pd = pd[:, cols], qd = qd[:, cols], N = length(cols),
    corrective_action_ratio = 1.0,
    backend = CUDABackend(), form = Polar(), T = Float64
)
result = madnlp(model; tol = 1e-8, print_level = MadNLPCore.ERROR,
                max_wall_time = 3600.0, # 900.0 in chunk sweep
                # default (ShiftedPreset) OR preset = MadNLPCore.CondensedPreset
)
```

---

## 3. Summary of Observed `MadNLP` / `CuMadNLP` Results (FP64, Cold Start, `tol = 1e-8`)

Every converged solve passed independent AC-OPF verification at the tight tier (`≤ 1e-6` p.u., worst observed `1.40e-07`, `0` false positives, objective agreement `≤ 7e-10` relative to Ipopt).

| Case | Workload (`n`) | `madnlp_cpu` seq | `madnlp_gpu` default seq | `madnlp_gpu` cond seq | `madnlp_gpu` default stacked | `madnlp_gpu` cond stacked |
|---|---|---:|---:|---:|---:|---:|
| `ACTIVSg200` | W2 (`256`) | `32.19/s` | `2.506/s` | `2.726/s` | `53.46/s` (`ch=256`) | `76.84/s` (`ch=256`) |
| `ACTIVSg500` | W2 (`256`) | `5.845/s` | `1.556/s` | `1.537/s` | `19.34/s` (`ch=256`) | `34.46/s` (`ch=256`) |
| `ACTIVSg2000` | W2 (`128`) | `0.774/s` | `1.000/s` | `1.158/s` | `2.241/s` (`ch=128`) | `5.302/s` (`ch=128`) |
| `ACTIVSg10k` | W2 (`64`) | `0.0605/s` | `0.327/s` | `0.392/s` | `0/s` (`ch=64` VRAM spill); peak `0.340/s` (`ch=4`) | `0.666/s` (`ch=64` primary; `2/3` under 900s); peak `0.801/s` (`ch=16`) |

---

## 4. Specific Questions for Maintainers

1. **KKT preset / linear solver options:** Beyond `ShiftedPreset` (GPU default) and `CondensedPreset`, are there recommended `CuMadNLP 0.12.1` / `cuDSS` options (e.g., `HybridCondensedKKTSystem`, `cudss_algorithm`, `cudss_ir`, `equality_treatment`, or `kkt_system`) that materially improve throughput or reduce memory on `ACTIVSg10k` stacked multi-period AC-OPF?
2. **Stacked `mpopf_model` formulation:** Is `mpopf_model(..., corrective_action_ratio = 1.0)` the idiomatic way to batch independent load scenarios in `ExaModelsPower v0.4.8`, or does a pure block-diagonal `ExaModel` without the redundant ramp constraints reduce `cuDSS` fill-in / memory significantly?
3. **`CondensedPreset` `chunk = 64` iteration variance on `ACTIVSg10k`:** Peak VRAM stayed at `~25.4 GiB` (no spill), yet across 6 identical runs (`3` primary + `3` sweep), 4 converged in `139–142` iterations (`92–100 s`), 1 took `377` iterations (`264 s`), and 1 stalled to `2,050` iterations (`900 s` wall-time cap). Is there a recommended regularization / inertia-correction setting to stabilize `CondensedPreset` at `~640k` buses?
4. **Memory pool behavior:** Testing with `JULIA_CUDA_MEMORY_POOL=none` (verified `pool_create() == nothing`) *increased* peak VRAM across all `ACTIVSg10k` stacked chunks (`19.6–21.9 GiB` delta for `ShiftedPreset` `ch=4..32`, `21.7–29.8 GiB` delta for `CondensedPreset` `ch=4..64`, vs `15.0–18.2 GiB` and `15.8–23.3 GiB` with the default pool), and `ShiftedPreset` `ch=64` still spilled past 32 GB (`31.3 GiB` total, timeout). Is there a recommended way to bound `cuDSS` workspace or `mpopf_model` temporary allocations so `ACTIVSg10k` stacks cleanly at lower peak VRAM?
