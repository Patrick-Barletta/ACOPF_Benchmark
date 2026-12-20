# Licence for documents and results

The documents in `docs/`, the result files in `results/` and `instances/manifest.json` are © 2026 TierZero Solutions, Inc. and are licensed under the Creative Commons Attribution 4.0 International licence (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

You may share and adapt them for any purpose, provided you give appropriate credit, link to the licence and indicate whether changes were made. To credit this work, cite it as described in `CITATION.cff`.

## Third-party source data

The benchmark instances are derived from the ACTIVSg200, ACTIVSg500, ACTIVSg2000 and ACTIVSg10k synthetic grids of the Texas A&M University Electric Grid Test Case Repository, as distributed with MATPOWER 8.1. This repository does not redistribute those case files; `scripts/fetch_cases.sh` downloads them. Instances built from them modify the source cases as described in `docs/BENCHMARK_PROTOCOL.md`, Sections 2 and 3. Cite the source grids as:

A. B. Birchfield, T. Xu, K. M. Gegner, K. S. Shetye and T. J. Overbye, "Grid Structural Characteristics as Validation Criteria for Synthetic Networks," *IEEE Transactions on Power Systems*, vol. 32, no. 4, pp. 3258–3265, July 2017.
