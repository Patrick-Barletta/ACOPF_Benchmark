#!/usr/bin/env python3
"""Build the suite's instance set from the source cases named in config/suite.toml.

    python3 tools/make_instances.py --config config/suite.toml --out instances

Every instance is a canonical MATPOWER file (BENCHMARK_PROTOCOL.md, section 2), so each
solver reads the same numbers through its own parser. Perturbations are drawn from seeds
derived from the suite's declared seed string. A manifest records every file's SHA-256.
"""
import argparse
import json
import os
import sys
import tomllib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mpcase as M  # noqa: E402


def write_instance(outdir, case_name, inst_id, case, meta, json_twin):
    path = os.path.join(outdir, case_name, inst_id + ".m")
    M.write_m(path, case, inst_id)
    if json_twin:
        with open(path[:-2] + ".json", "w") as f:
            json.dump({k: (v if k == "baseMVA" else v.tolist()) for k, v in case.items()}, f)
    return {"id": inst_id, "case": case_name, "workload": meta["workload"],
            "file": os.path.relpath(path, outdir).replace(os.sep, "/"),
            "sha256": M.sha256_file(path), "nb": len(case["bus"]), "ng": len(case["gen"]),
            "nl": len(case["branch"]), "meta": meta}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--json-twin", action="store_true", help="also write each instance as plain JSON arrays")
    ap.add_argument("--only", nargs="*", help="restrict to these case names")
    args = ap.parse_args()

    with open(args.config, "rb") as f:
        cfg = tomllib.load(f)
    suite = cfg["suite"]
    root = os.path.dirname(os.path.dirname(os.path.abspath(args.config)))
    manifest = {"schema": "acopf-manifest-v1", "suite": suite, "tiers": cfg["tiers"], "cases": {}, "instances": []}

    for name, spec in cfg["cases"].items():
        if args.only and name not in args.only:
            continue
        src_path = spec["source"] if os.path.isabs(spec["source"]) else os.path.join(root, spec["source"])
        src_sha = M.sha256_file(src_path)
        want = spec.get("source_sha256", "")
        if want and want != src_sha:
            sys.exit(f"{name}: source hash {src_sha} does not match the pinned {want}")
        base, log = M.canonicalize(M.load_m(src_path), suite.get("angle_cap_deg", 60.0))
        os.makedirs(os.path.join(args.out, name), exist_ok=True)
        nb, nl = len(base["bus"]), len(base["branch"])
        manifest["cases"][name] = {"source": spec["source"], "source_sha256": src_sha, "canonical_log": log,
                                   "nb": nb, "ng": len(base["gen"]), "nl": nl}

        # W1: the base case
        manifest["instances"].append(write_instance(args.out, name, f"{name}__W1__base", base,
                                                    {"workload": "W1"}, args.json_twin))

        # W2: load perturbations on a fixed topology
        k2 = int(spec.get("k_load", 0))
        lo, hi = suite["load_global_range"]
        blo, bhi = suite["load_bus_range"]
        seed2 = M.seed_from(f"{suite['seed_string']}:{name}:W2")
        rng = np.random.default_rng(seed2)
        pd_tab, qd_tab = np.zeros((nb, k2)), np.zeros((nb, k2))
        for k in range(k2):
            factor = rng.uniform(lo, hi) * rng.uniform(blo, bhi, nb)
            inst = {**base, "bus": base["bus"].copy()}
            inst["bus"][:, M.PD] *= factor
            inst["bus"][:, M.QD] *= factor
            pd_tab[:, k], qd_tab[:, k] = inst["bus"][:, M.PD], inst["bus"][:, M.QD]
            manifest["instances"].append(write_instance(
                args.out, name, f"{name}__W2__{k:04d}", inst,
                {"workload": "W2", "seed": seed2, "index": k, "total_pd_mw": float(inst["bus"][:, M.PD].sum())},
                args.json_twin))
        if k2:
            # the same K scenarios as one table per quantity, for arms that stack them
            for ext, tab in ((".Pd", pd_tab), (".Qd", qd_tab)):
                p = os.path.join(args.out, name, f"{name}__W2__stack{ext}")
                np.savetxt(p, tab, fmt="%.17g", delimiter="\t")
                manifest["cases"][name]["stack" + ext] = {
                    "file": os.path.relpath(p, args.out).replace(os.sep, "/"), "sha256": M.sha256_file(p)}

        # W2x (Amendment 1): a larger load set for the optional batch-scaling table.
        # It has its own seed, so W1, W2 and W3 files are the same with or without it.
        kx = int(spec.get("k_load_x", 0))
        if kx:
            seedx = M.seed_from(f"{suite['seed_string']}:{name}:W2x")
            rngx = np.random.default_rng(seedx)
            for k in range(kx):
                factor = rngx.uniform(lo, hi) * rngx.uniform(blo, bhi, nb)
                inst = {**base, "bus": base["bus"].copy()}
                inst["bus"][:, M.PD] *= factor
                inst["bus"][:, M.QD] *= factor
                manifest["instances"].append(write_instance(
                    args.out, name, f"{name}__W2x__{k:04d}", inst,
                    {"workload": "W2x", "seed": seedx, "index": k,
                     "total_pd_mw": float(inst["bus"][:, M.PD].sum())}, args.json_twin))
        manifest["cases"][name]["k_load_x"] = kx

        # W3: single-branch outages that leave the network connected
        k3 = int(spec.get("k_outage", 0))
        seed3 = M.seed_from(f"{suite['seed_string']}:{name}:W3")
        rng = np.random.default_rng(seed3)
        made = 0
        for j in rng.permutation(nl):
            if made >= k3:
                break
            br = np.delete(base["branch"], j, axis=0)
            if M.components(base["bus"], br)[0] != 1:
                continue
            inst = {**base, "branch": br}
            manifest["instances"].append(write_instance(
                args.out, name, f"{name}__W3__{made:04d}", inst,
                {"workload": "W3", "seed": seed3, "index": made, "removed_branch_row": int(j),
                 "removed_from_to": [int(base["branch"][j, M.F_BUS]), int(base["branch"][j, M.T_BUS])]},
                args.json_twin))
            made += 1
        manifest["cases"][name]["k_load"], manifest["cases"][name]["k_outage"] = k2, made
        print(f"{name}: {nb} buses, {nl} branches; W2 x{k2}, W2x x{kx}, W3 x{made}; canonical changes {log}")

    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    print(f"wrote {len(manifest['instances'])} instances and {os.path.join(args.out, 'manifest.json')}")


if __name__ == "__main__":
    main()
