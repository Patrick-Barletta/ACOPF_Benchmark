# Adding ArcWake (or any other solver) to the benchmark

A solver joins by reading the suite's instance files and writing two kinds of file. Nothing else is needed, and nothing about the solver's internals is exposed.

## 1. What to read

- `instances/manifest.json` lists every instance: `id`, `case`, `workload`, `file`, `sha256`, and the bus, generator and branch counts.
- Each instance is a canonical MATPOWER file. `make_instances.py --json-twin` also writes it as plain JSON arrays (`baseMVA`, `bus`, `gen`, `branch`, `gencost`) with the same columns, if that is easier to load.
- Solve the instances of one case and one workload per run, in manifest order.

The solver must implement the model contract in `BENCHMARK_PROTOCOL.md`, Section 2. The points most likely to differ from an existing engine:

- Angle-difference limits are enforced on every branch (±60° where the source left them open).
- The thermal limit applies to apparent power at both ends.
- Bus shunts are constant admittance.
- The cost is quadratic in MW.
- Cold start means no information from another solve.

## 2. What to write

### A solution file per solve

`results/solutions/<run name>/<instance id>.json`

```json
{"schema": "acopf-solution-v1", "instance": "ACTIVSg10k__W2__0007",
 "vm": [1.02, 1.01], "va": [0.0, -0.013], "pg": [1.5], "qg": [0.2]}
```

- `vm`, `va`: one entry per bus, in the order of the instance file's bus rows. Per unit and radians.
- `pg`, `qg`: one entry per generator, in the order of the file's generator rows. Per unit on `baseMVA`.

These four arrays are all the verifier uses.

### A results file per run

`results/<run name>.jsonl`, one JSON object per line.

**Header, first line.**

```json
{"record": "header", "schema": "acopf-result-v1", "arm": "arcwake", "variant": "fp64",
 "mode": "batch", "case": "ACTIVSg10k", "workload": "W2", "repeat": 0,
 "precision": "FP64", "start": "cold", "solver_tol": 1e-8,
 "options": {"batch_size": "64"},
 "env": {"cpu": "...", "gpu": "...", "driver": "...", "build": "<commit or binary hash>"}}
```

**One line per solve.**

```json
{"record": "solve", "instance": "ACTIVSg10k__W2__0007", "status": "converged",
 "reported_success": true, "objective": 2473921.5, "iterations": 41,
 "t_setup": 0.0021, "t_solve": null, "t_extract": 0.0004, "batch_id": 0,
 "solution_file": "solutions/arcwake__fp64__ACTIVSg10k__W2__r0/ACTIVSg10k__W2__0007.json"}
```

- Solved one at a time: give `t_solve` in seconds and set `batch_id` to `null`.
- Solved in a batch: set `t_solve` to `null`, give the batch's id, and write one batch line.

**One line per batch.**

```json
{"record": "batch", "batch_id": 0, "size": 64, "t_wall": 0.412,
 "instances": ["ACTIVSg10k__W2__0000", "..."]}
```

`t_wall` runs from the moment the batch's data is in host memory to the moment every solution of the batch is back in host memory. A batch holds instances of one case and one workload.

**Footer, last line.**

```json
{"record": "footer", "t_run_wall": 1.93, "t_warmup": 3.2, "n": 64}
```

## 3. Timing rules that bind every arm

1. One uncounted warm-up solve or batch before the clock starts. Report its time as `t_warmup`.
2. `t_setup` is everything between opening the instance file and being ready to solve it: parsing, building, uploading.
3. Anything needed for a new instance belongs in `t_solve` or `t_wall`. A symbolic factorization, a pattern analysis or a kernel selection that depends on the instance is solve time.
4. In the cold-start table, nothing carries from one instance or batch to the next except compiled code and allocated memory.
5. Every failed or skipped instance still gets a solve line, with `reported_success` false.

## 4. Then

```
python3 tools/verify_solutions.py --instances instances --results results/arcwake__*.jsonl
python3 tools/score.py --instances instances --verified results/*.verified.jsonl --out report.md
```

The verifier decides what counts. A solve the solver calls converged and the verifier rejects is listed under "reported, not verified".
