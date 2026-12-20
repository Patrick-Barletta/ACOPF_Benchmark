#!/usr/bin/env python3
"""Neutral verifier: judge every solution in a results file against the instance it claims to solve.

    python3 tools/verify_solutions.py --instances instances --results results/madnlp_gpu.jsonl

Writes <results>.verified.jsonl beside the input. No solver's own status, objective or
residual is used: each solution's voltages and dispatch are put through the AC equations
of the model contract (tools/mpcase.py) and the objective is recomputed from the costs.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpcase as M  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True, help="directory holding manifest.json")
    ap.add_argument("--results", required=True, nargs="+", help="one or more results .jsonl files")
    ap.add_argument("--skip-hash", action="store_true", help="do not re-hash instance files (faster reruns)")
    args = ap.parse_args()

    with open(os.path.join(args.instances, "manifest.json")) as f:
        manifest = json.load(f)
    by_id = {i["id"]: i for i in manifest["instances"]}
    tiers = manifest["tiers"]
    cache, hashed = {}, set()

    def instance(inst_id):
        meta = by_id[inst_id]
        path = os.path.join(args.instances, meta["file"])
        if not args.skip_hash and inst_id not in hashed:
            if M.sha256_file(path) != meta["sha256"]:
                sys.exit(f"{inst_id}: instance file does not match the manifest hash")
            hashed.add(inst_id)
        if inst_id not in cache:
            if len(cache) > 8:
                cache.clear()
            cache[inst_id] = M.load_m(path)
        return cache[inst_id]

    for res_path in args.results:
        if res_path.endswith(".verified.jsonl"):
            continue
        out_path = res_path[:-6] + ".verified.jsonl" if res_path.endswith(".jsonl") else res_path + ".verified.jsonl"
        base = os.path.dirname(os.path.abspath(res_path))
        n = ok_t = ok_l = 0
        with open(res_path) as fin, open(out_path, "w") as fout:
            for line in fin:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("record") == "solve":
                    n += 1
                    v = {"checked": False}
                    sol_file = rec.get("solution_file")
                    if rec["instance"] not in by_id:
                        v["error"] = "unknown instance id"
                    elif not sol_file or not os.path.exists(os.path.join(base, sol_file)):
                        v["error"] = "no solution file"
                    else:
                        try:
                            with open(os.path.join(base, sol_file)) as f:
                                sol = json.load(f)
                            if sol.get("instance") != rec["instance"]:
                                raise ValueError("solution file names another instance")
                            ev = M.evaluate(instance(rec["instance"]), sol["vm"], sol["va"], sol["pg"], sol["qg"])
                            ev.pop("flows", None)
                            w = M.worst(ev)
                            v = {"checked": True, **ev, "worst": w,
                                 "ok_tight": bool(w <= tiers["tight"]), "ok_loose": bool(w <= tiers["loose"])}
                            ok_t += v["ok_tight"]
                            ok_l += v["ok_loose"]
                        except (ValueError, KeyError, json.JSONDecodeError) as e:
                            v["error"] = str(e)
                    rec["verify"] = v
                fout.write(json.dumps(rec) + "\n")
        print(f"{res_path}: {n} solves, {ok_t} verified at {tiers['tight']:g}, {ok_l} at {tiers['loose']:g} -> {out_path}")


if __name__ == "__main__":
    main()
