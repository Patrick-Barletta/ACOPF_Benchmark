#!/usr/bin/env python3
"""Self-test of the Python side with no Julia and no GPU.

    pip install pypower
    python3 tests/selftest_pypower.py --instances instances --case ACTIVSg200 --out results_selftest

Solves the case's instances with PYPOWER's interior-point OPF (a fourth, independent
implementation) and writes them in the suite's result format, as three arms:
  pypower            honest sequential results
  pypower_broken     the same solutions with one voltage nudged, still reported as solved
  pypower_batch      the same solutions reported as one batch
Then run tools/verify_solutions.py and tools/score.py on the output. The verifier should
accept the first and third arms and reject every solve of the second.
PYPOWER ignores angle-difference limits by default, so a solution can fail the angle check.
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import mpcase as M  # noqa: E402


def solve(case):
    from pypower.api import ppoption, runopf
    nb = len(case["bus"])
    ppc = {"version": "2", "baseMVA": case["baseMVA"], "bus": case["bus"].copy(),
           "gen": np.column_stack([case["gen"], np.zeros((len(case["gen"]), 11))]),
           "branch": case["branch"].copy(), "gencost": case["gencost"].copy()}
    opt = ppoption(VERBOSE=0, OUT_ALL=0, PDIPM_FEASTOL=1e-9, PDIPM_GRADTOL=1e-9,
                   PDIPM_COMPTOL=1e-9, PDIPM_COSTTOL=1e-9, PDIPM_MAX_IT=300, OPF_VIOLATION=1e-9)
    t0 = time.perf_counter()
    r = runopf(ppc, opt)
    dt = time.perf_counter() - t0
    assert len(r["bus"]) == nb
    base = case["baseMVA"]
    sol = {"vm": r["bus"][:, M.VM].tolist(), "va": np.radians(r["bus"][:, M.VA]).tolist(),
           "pg": (r["gen"][:, M.PG] / base).tolist(), "qg": (r["gen"][:, M.QG] / base).tolist()}
    return bool(r["success"]), float(r["f"]), dt, sol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True)
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    with open(os.path.join(args.instances, "manifest.json")) as f:
        manifest = json.load(f)
    insts = [i for i in manifest["instances"] if i["case"] == args.case]
    if args.limit:
        insts = insts[: args.limit]
    arms = ("pypower", "pypower_broken", "pypower_batch")
    files = {}
    for arm in arms:
        os.makedirs(os.path.join(args.out, "solutions", arm), exist_ok=True)
        files[arm] = open(os.path.join(args.out, arm + ".jsonl"), "w")
        files[arm].write(json.dumps({
            "record": "header", "schema": "acopf-result-v1", "arm": arm, "variant": "pips",
            "mode": "batch" if arm.endswith("batch") else "sequential", "case": args.case, "workload": "all",
            "repeat": 0, "precision": "FP64", "start": "cold", "solver_tol": 1e-9,
            "env": {"note": "self-test fixture, not a benchmark arm"}}) + "\n")
    t_run = time.perf_counter()
    total, ids = 0.0, []
    for inst in insts:
        case = M.load_m(os.path.join(args.instances, inst["file"]))
        ok, obj, dt, sol = solve(case)
        total += dt
        ids.append(inst["id"])
        for arm in arms:
            s = dict(sol)
            if arm == "pypower_broken":
                s["vm"] = list(s["vm"])
                s["vm"][0] += 1e-3
            rel = f"solutions/{arm}/{inst['id']}.json"
            with open(os.path.join(args.out, rel), "w") as f:
                json.dump({"schema": "acopf-solution-v1", "instance": inst["id"], **s}, f)
            rec = {"record": "solve", "instance": inst["id"], "status": "success" if ok else "failed",
                   "reported_success": ok, "objective": obj, "iterations": None, "t_setup": 0.0,
                   "t_solve": None if arm.endswith("batch") else dt, "t_extract": 0.0,
                   "batch_id": 0 if arm.endswith("batch") else None, "solution_file": rel}
            files[arm].write(json.dumps(rec) + "\n")
        print(f"{inst['id']}: success={ok} objective={obj:.4f} {dt:.2f}s")
    files["pypower_batch"].write(json.dumps({"record": "batch", "batch_id": 0, "size": len(ids),
                                              "t_wall": total, "instances": ids}) + "\n")
    for arm in arms:
        files[arm].write(json.dumps({"record": "footer", "t_run_wall": time.perf_counter() - t_run,
                                     "t_warmup": 0.0, "n": len(ids)}) + "\n")
        files[arm].close()


if __name__ == "__main__":
    main()
