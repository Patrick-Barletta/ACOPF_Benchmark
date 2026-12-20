# AC-OPF throughput benchmark: protocol (`acopf-bench-v1`)

15 December 2026 · Declared before any run

This protocol fixes what is solved, how it is timed and what counts, so that a throughput figure for ArcWake can stand beside one for MadNLP with ExaModels and one for Ipopt. Everything in it is decided before the first number exists. A change after that is a new suite version.

## 1. What the suite can and cannot support

**It supports** sentences of this form: "On case C, workload W, cold start, double precision, on this machine, arm A produced N verified solves per second at the tight tier, against M for arm B."

**It does not support** "faster than MadNLP" without the case, workload, tier and mode. It also says nothing about solution quality beyond local optimality, about mixed precision unless the separate table is run, or about any other hardware.

## 2. The model contract

Every arm solves the same nonlinear program. Per unit on `baseMVA`, angles in radians.

**Variables.** Voltage magnitude `vm` and angle `va` per bus. Active and reactive output `pg`, `qg` per generator.

**Bounds.** `vmin ≤ vm ≤ vmax`, `pmin ≤ pg ≤ pmax`, `qmin ≤ qg ≤ qmax`. The reference bus has `va = 0`.

**Branches.** MATPOWER's π-model. With series admittance `ys = 1/(r + jx)`, charging `b`, and complex tap `t = τ·e^{jθ}`:

- `Ytt = ys + j·b/2`, `Yff = Ytt / τ²`, `Yft = −ys / conj(t)`, `Ytf = −ys / t`
- `Sf = Vf · conj(Yff·Vf + Yft·Vt)`, `St = Vt · conj(Ytf·Vf + Ytt·Vt)`

**Balance at each bus.** Generation minus load equals the sum of branch flows leaving the bus plus the shunt, where the shunt draws `vm²·(Gs − j·Bs)/baseMVA`. Loads are constant power. Shunts are constant admittance.

**Limits.** `|Sf| ≤ rateA` and `|St| ≤ rateA` on every branch. `angmin ≤ va_f − va_t ≤ angmax` on every branch.

**Objective.** `Σ c2·P² + c1·P + c0` with `P = pg·baseMVA` in MW, in dollars per hour.

### Canonical instance files

Parsers disagree about defaults. ExaPowerIO reads angle limits as written, PowerModels replaces open ones with ±60°, and each fills a missing rating its own way. So no arm reads a source case. `tools/make_instances.py` writes canonical files that leave nothing to a default:

1. Out-of-service generators and branches and isolated buses are removed.
2. The network must be one island.
3. Costs must be polynomial of degree two or less, and are written as `c2 c1 c0`.
4. There is exactly one reference bus, and it has a generator.
5. A tap of 0 is written as 1.
6. Angle-difference limits of 0/0, or wider than ±60°, are written as ±60°.
7. A rating of 0 is replaced by the limit the voltage and angle bounds imply: `|y|·max(vf, vt)·sqrt(vf² + vt² − 2·vf·vt·cos θmax)` at the upper voltage bounds, rounded up to 0.01 MVA.
8. No operating point travels in the file: `Vm = 1`, `Va = 0`, `Pg = Qg = 0`.

Numbers are written as the shortest text that reads back to the same double. The manifest records each file's SHA-256 and the count of each change. For ACTIVSg10k the changes are 548 generators removed, 12,701 angle limits written as ±60° and 2,462 ratings filled.

Because of rules 6 and 7, objective values here are not comparable with published PGLib or MATPOWER figures for the same case names.

## 3. Instances and workloads

Source cases: ACTIVSg200, ACTIVSg500, ACTIVSg2000 and ACTIVSg10k from the MATPOWER repository, pinned by hash in `config/suite.toml`.

| Workload | What varies | Default count (200 / 500 / 2000 / 10k) |
|---|---|---|
| W1 | Nothing: the base case | 1 each |
| W2 | Loads. Each instance scales every bus by one global factor in [0.90, 1.03] times a per-bus factor in [0.95, 1.05], with P and Q scaled together | 256 / 256 / 128 / 64 |
| W3 | Topology. Each instance removes one branch whose loss leaves the network connected | 173 / 256 / 128 / 64 (the 200-bus case has only 173 such branches) |

Seeds are `int(sha256("acopf-bench-v1:<case>:<workload>")[:8], 16)`. W2 also exists as two load tables per case, for arms that solve many scenarios as one program.

W1 measures time to solution. W2 and W3 measure throughput. W3 is the contingency-sweep shape and cannot be stacked into one program by the open-source arms.

## 4. Arms

| Arm | Model | Solver | Device | Mode |
|---|---|---|---|---|
| `ipopt_exa` | ExaModelsPower, polar | Ipopt through NLPModelsIpopt | CPU | one at a time; N side by side |
| `madnlp_cpu` | ExaModelsPower, polar | MadNLP | CPU | one at a time |
| `madnlp_gpu` | ExaModelsPower, polar | MadNLP through CuMadNLP with cuDSS, default preset | GPU | one at a time; stacked (W2) |
| `madnlp_gpu` / `condensed` | same | same, `preset = CondensedPreset` | GPU | one at a time; stacked (W2) |
| `powermodels_ipopt` | PowerModels | Ipopt | CPU | one at a time (reference, optional) |
| `arcwake` | its own | its own | GPU | whatever it does natively |

Declared for every run, in the result header: solver tolerance, every non-default option, linear solver, precision, start, mode, package versions, CPU and GPU.

The primary table is double precision, cold start, solver tolerance `1e-8`. Each arm may also be run at one looser tolerance of its choosing, declared before the run, for the loose tier.

The CPU linear solver is MUMPS unless an HSL licence is installed, in which case MA27 is used and reported. That choice changes CPU times materially and must be stated beside them.

## 5. Timing

1. **Warm-up is excluded.** Each process solves its first instance once, uncounted, to absorb compilation and device initialization. The warm-up time is reported.
2. **Three intervals are recorded per solve.** `t_setup` runs from opening the instance file to a model ready to solve. `t_solve` is the solver call, with the GPU synchronized before the clock stops. `t_extract` brings the solution to host memory.
3. **Solver throughput** is counted solves divided by the sum of `t_solve`. For a batch it is counted solves divided by the batch's wall time.
4. **End-to-end throughput** adds `t_setup` and `t_extract`. For side-by-side processes it is counted solves divided by the wall time from the first start to the last end.
5. **Whatever an arm needs per new instance belongs in `t_solve` or `t_setup`.** Symbolic factorization for a new sparsity pattern is solve time. Nothing may be carried from one instance to the next in the cold-start table except compiled code and allocated memory.
6. **Three repeats.** The median is reported with the range.
7. **The machine is otherwise idle,** and the same machine runs every arm.

## 6. What counts

A solver's own status, residual and objective are recorded and never used.

`tools/verify_solutions.py` takes each solution's `vm`, `va`, `pg`, `qg`, evaluates the contract of Section 2 and recomputes the objective. A solution is **verified** at a tier when its largest violation over power balance, voltage, generation, thermal and angle limits is at most the tier's threshold: `1e-6` (tight) or `1e-4` (loose), per unit and radians.

A solve **counts** at a tier when it is verified at that tier and its recomputed objective is within `1e-4` relative of the best verified objective any arm reached on that instance. The second condition stops a loosely converged point from scoring the same as a converged one.

The report also gives, per arm: solves reported successful that failed verification, the largest violation seen, and instances no arm solved.

## 7. Run plan

`scripts/run_all.sh` runs every open-source arm on every case and workload, three repeats, then verifies and scores. ArcWake's results are added as files in the same format (`ARCWAKE_ADAPTER.md`).

Optional tables, each reported separately and never mixed into the primary one:

- **Warm start (W2 only).** Each arm may start from its own verified W1 solution.
- **Reduced or mixed precision.** Any arm, with the precision in the header.
- **Loose tolerance.** As declared in Section 4.

## 8. Predictions

Recorded on 15 December 2026, before any arm had run. The owner recorded none. The proposer's are below. Its record on this project's earlier predictions was 32 held of 48.

They are for the protocol as written: cold start, double precision, tight tier, and 64 W2 instances on the 10k case.

| # | Quantity | Proposer's prediction | Result | Held? |
|---|---|---|---|---|
| 1 | ArcWake, ACTIVSg10k, W2, counted solves/s | 5 to 45 | | |
| 2 | `madnlp_gpu` one at a time, ACTIVSg10k, W2, counted solves/s | 0.08 to 0.5 | | |
| 3 | `madnlp_gpu` stacked, ACTIVSg10k, W2, counted solves/s | 0.5 to 3, or exactly 0 because the chunk does not converge (about one chance in four) | | |
| 4a | `ipopt_exa` side by side on 8 cores with MUMPS, ACTIVSg10k, W2, counted solves/s | 0.25 to 1 | | |
| 4b | Row 4a against row 2 | Row 4a is at least as high | | |
| 5a | Smallest case on which ArcWake's W2 lead over the best open-source arm exceeds 2× | ACTIVSg200, so the lead exceeds 2× on every case | | |
| 5b | ArcWake's lead on W3 against its lead on W2, per case | Smaller on W3 for every case | | |
| 6 | Share of ArcWake's reported successes that verify at the tight tier | 90% or more | | |

Notes fixed with the predictions:

- **Row 1 rests on a guess about the 527 figure.** The proposer assumes that figure was measured warm-started or at a large batch. If it was cold, cost-optimal and double precision, row 1 is low by about ten times.
- **If `k_load` for ACTIVSg10k is raised to 512 before the first run,** row 1 becomes 10 to 180. The other rows do not change.
- **Rows 1 to 4 imply** a lead for ArcWake of 3× to 50× on the 10k case. That is not scored separately.
- **Row 6 has a known risk.** Two residuals quoted from ArcWake on 15 December, `9.93e-5` and `9.08e-5` Mvar, sit just under the tight threshold of `1e-4` Mvar. If its stopping tolerance equals the threshold, a small difference in how the residual is measured fails many solves at once.

## 9. Limits

- **The stacked arm advances every scenario together.** One hard scenario slows or fails the whole chunk. Report it beside the one-at-a-time arm, never in its place.
- **Counts are small for the 10k case.** 64 instances per workload gives a throughput figure, not a distribution.
- **Local optimality only.** Two arms can both count with objectives that differ inside the tolerance.
- **The suite measures the solver.** It does not measure ArcWake's screening pipeline, restoration planning or certificates.
- **One machine.** A desktop GPU with 32 GB will not stack the largest chunks that a data-center card would.

## 10. Status of this suite

| Part | State |
|---|---|
| Canonicalization, instance generation, manifest | Run on all four cases. Files read back bit-identical. |
| AC evaluator | Matches PYPOWER's admittance matrices to `1e-12` at random voltages on all four cases, including 970 off-nominal taps and 5 phase shifters in the 10k case. |
| Verifier and scorer | Run end to end on PYPOWER solutions for ACTIVSg200 (13 of 13 verified at `1e-6`), with a corrupted arm rejected 13 of 13 and batch and side-by-side modes scored. |
| Parallel launcher | Run with dummy workers. |
| **Julia runners** | **Written against the package sources at the pinned versions. Never executed: no Julia or GPU was available where the suite was written.** Expect to fix small errors in the smoke test. |

## 11. Amendment 1, 17 December 2026, before any run

Made after two days of work on ArcWake's own pipelines and before any arm of this suite has produced a number. Nothing in Sections 1 to 7 is relaxed.

1. **What the 527 to 553 solves per second figure is.** It was measured on ArcWake's screening path: warm-started from the state's control solution, FP32 factorization with an FP64 retry, batches of 256, stopping at residuals of `1e-6`. That is the assumption the note under Section 8 made. Under this protocol it belongs in the optional tables (warm start, reduced precision), never in the primary one.
2. **ArcWake's stopping tolerance.** Its strict tier stops at `1e-6` per unit, which is the tight threshold itself. Its largest audited residuals sit at `9.99e-7`. For the primary table it runs at solver tolerance `1e-8` like every other arm. If that needs a solver option that does not exist yet, the option is added before the freeze and named in the result header. Run at `1e-6`, its solves are expected to count at the loose tier only.
3. **Batch-scaling table (optional, any arm).** The primary W2 count for ACTIVSg10k stays at 64, which is below ArcWake's design batch of 256. A further workload `W2x` of 1,024 load instances per case, generated by the same rule from seed string `acopf-bench-v1:<case>:W2x`, supports a table of counted solves per second at batch sizes 64, 256 and 1,024. Any arm may enter it. It is reported beside the primary table and never in its place.
4. **One build per arm.** Each arm runs from one tagged commit, and its hash is in every result header. For ArcWake, state which solver header the build uses. A one-ULP difference between two ArcWake builds changed convergence tiers on about 5.5% of cells of a hard case on 17 December, so results from two builds are not pooled.
5. **Smoke test, then freeze, then count.** The Julia runners have never been executed. A smoke test on ACTIVSg200, W1 only, with its outputs discarded, is where they get fixed. Every fix is listed. Then the suite, the runners, the ArcWake adapter and every driver script are committed and tagged, and the counted runs start from that tag. After the first counted number, a change is a new suite version.
6. **The verifier was tested for non-finite input** on 17 December: NaN, `+inf` and `-inf` in each of `vm`, `va`, `pg`, `qg` are rejected, 12 of 12. Two other verifiers on this project had passed NaN silently.
7. **Configuration review.** Before the counted runs, the `madnlp_gpu` options are checked against the package's own GPU examples at the pinned versions, and the configuration is offered to the MadNLP maintainers for comment. A benchmark run by one side is weaker than one whose settings the other side has seen.

The predictions of Section 8 are unchanged.
