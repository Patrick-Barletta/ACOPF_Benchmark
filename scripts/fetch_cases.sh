#!/usr/bin/env bash
# Download the four source cases from MATPOWER 8.1 into cases_src/.
# make_instances.py refuses a file whose SHA-256 differs from the one pinned in config/suite.toml.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p cases_src
cd cases_src
for c in case_ACTIVSg200 case_ACTIVSg500 case_ACTIVSg2000 case_ACTIVSg10k; do
  [ -f "$c.m" ] || curl -fsSL -o "$c.m" "https://raw.githubusercontent.com/MATPOWER/matpower/8.1/data/$c.m"
  sha256sum "$c.m"
done
