# AC-OPF benchmark report: acopf-bench-v1

Verifier tiers: tight 1e-06, loose 0.0001 (per unit, radians). Objective tolerance 0.0001 relative to the best verified objective per instance.

A solve counts only if the neutral verifier accepts it and its objective matches the best verified one. Throughput is counted solves per second of solver time; `e2e` adds per-instance setup and extraction.

## Workload W1

| case | arm | variant | mode | start | n | reported | counted (tight) | counted (loose) | solves/s (tight) | range over repeats | solves/s (loose) | solves/s e2e | median s/solve [IQR] | reported, not verified | max violation |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|---:|---:|
| ACTIVSg10k | madnlp_gpu | condensed-tol1e-08 | sequential | cold | 1 | 1 | 1 | 1 | 0.2792 | 0.279–0.279 (1) | 0.2792 | 0.2252 | 3.58 [3.58, 3.58] | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | tol1e-08 | sequential | cold | 1 | 1 | 1 | 1 | 0.262 | 0.262–0.262 (1) | 0.262 | 0.2557 | 3.82 [3.82, 3.82] | 0 | 1.40e-07 |

## Workload W2

| case | arm | variant | mode | start | n | reported | counted (tight) | counted (loose) | solves/s (tight) | range over repeats | solves/s (loose) | solves/s e2e | median s/solve [IQR] | reported, not verified | max violation |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|---:|---:|
| ACTIVSg10k | madnlp_gpu | condensed-stack16-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.8332 | 0.833–0.833 (1) | 0.8332 | 0.8139 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | condensed-stack32-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.4118 | 0.412–0.412 (1) | 0.4118 | 0.4062 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | condensed-stack4-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.6962 | 0.696–0.696 (1) | 0.6962 | 0.6884 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | condensed-stack64-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.5891 | 0.589–0.589 (1) | 0.5891 | 0.5726 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | condensed-stack8-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.7659 | 0.766–0.766 (1) | 0.7659 | 0.7576 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | stack16-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.3334 | 0.333–0.333 (1) | 0.3334 | 0.33 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | stack32-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.2769 | 0.277–0.277 (1) | 0.2769 | 0.2743 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | stack4-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.3453 | 0.345–0.345 (1) | 0.3453 | 0.3435 | n/a (batch) | 0 | 1.40e-07 |
| ACTIVSg10k | madnlp_gpu | stack64-tol1e-08 | stacked | cold | 64 | 0 | 0 | 0 | 0 | 0–0 (1) | 0 | 0 | n/a (batch) | 0 | 5.72e+02 |
| ACTIVSg10k | madnlp_gpu | stack8-tol1e-08 | stacked | cold | 64 | 64 | 64 | 64 | 0.2662 | 0.266–0.266 (1) | 0.2662 | 0.2652 | n/a (batch) | 0 | 1.40e-07 |

## Cross-arm checks

- Instances attempted by at least one arm: 65.
- Instances no arm solved at the loose tier: 0.
- madnlp_gpu/condensed-stack16-tol1e-08: largest objective gap to the best verified solution 1.09e-10 over 64 tight-verified solves.
- madnlp_gpu/condensed-stack32-tol1e-08: largest objective gap to the best verified solution 1.53e-11 over 64 tight-verified solves.
- madnlp_gpu/condensed-stack4-tol1e-08: largest objective gap to the best verified solution 1.46e-10 over 64 tight-verified solves.
- madnlp_gpu/condensed-stack64-tol1e-08: largest objective gap to the best verified solution 1.68e-11 over 64 tight-verified solves.
- madnlp_gpu/condensed-stack8-tol1e-08: largest objective gap to the best verified solution 2.22e-10 over 64 tight-verified solves.
- madnlp_gpu/condensed-tol1e-08: largest objective gap to the best verified solution 2.17e-11 over 1 tight-verified solves.
- madnlp_gpu/stack16-tol1e-08: largest objective gap to the best verified solution 1.25e-10 over 64 tight-verified solves.
- madnlp_gpu/stack32-tol1e-08: largest objective gap to the best verified solution 1.91e-11 over 64 tight-verified solves.
- madnlp_gpu/stack4-tol1e-08: largest objective gap to the best verified solution 1.22e-10 over 64 tight-verified solves.
- madnlp_gpu/stack8-tol1e-08: largest objective gap to the best verified solution 1.04e-10 over 64 tight-verified solves.
- madnlp_gpu/tol1e-08: largest objective gap to the best verified solution 0.00e+00 over 1 tight-verified solves.

## Runs

- `madnlp_gpu__condensed-stack16-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/condensed-stack16-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40.5 s, run wall 84.04 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__condensed-stack32-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/condensed-stack32-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40.2 s, run wall 161.2 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__condensed-stack4-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/condensed-stack4-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 39.7 s, run wall 114.5 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__condensed-stack64-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/condensed-stack64-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40 s, run wall 114.9 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__condensed-stack8-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/condensed-stack8-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 41.5 s, run wall 94.71 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__condensed-tol1e-08__ACTIVSg10k__W1__r0.verified.jsonl`: arm madnlp_gpu/condensed-tol1e-08, ACTIVSg10k W1, repeat 0, tol 1e-08, warm-up 26.6 s, run wall 4.769 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__stack16-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/stack16-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40.8 s, run wall 199.3 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__stack32-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/stack32-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 39.9 s, run wall 237 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__stack4-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/stack4-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40.1 s, run wall 204.6 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__stack64-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/stack64-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 41.3 s, run wall 316.2 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__stack8-tol1e-08__ACTIVSg10k__W2__r0.verified.jsonl`: arm madnlp_gpu/stack8-tol1e-08, ACTIVSg10k W2, repeat 0, tol 1e-08, warm-up 40.5 s, run wall 251 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
- `madnlp_gpu__tol1e-08__ACTIVSg10k__W1__r0.verified.jsonl`: arm madnlp_gpu/tol1e-08, ACTIVSg10k W1, repeat 0, tol 1e-08, warm-up 19.6 s, run wall 4.273 s, env {"cuda_runtime": "13.5.0", "gpu": "NVIDIA GeForce RTX 5090", "cpu_threads": 16, "julia_threads": 1, "julia": "1.12.4", "git_commit": "27d7f4d5a9ba5827b51c1dbbf27b70964654262f", "packages": {"ExaModels": "0.15.0", "CuMadNLP": "0.12.1", "MadNLP": "0.12.1", "CUDA": "6.6.0", "HSL": "0.5.7", "CUDSS": "1.
