#!/usr/bin/env python3
"""Score verified results across arms and write the comparison tables.

    python3 tools/score.py --instances instances --verified results/*.verified.jsonl --out report.md

A solve COUNTS at a tier when (a) the neutral verifier accepts it at that tier and
(b) its recomputed objective is within obj_rel_tol of the best verified objective any
arm reached on that instance. Throughput is counted solves per second.
"""
import argparse
import json
import os
import statistics
import sys
from collections import defaultdict


def load(paths):
    runs = []
    for p in paths:
        run = {"path": p, "header": {}, "solves": [], "batches": {}, "footer": {}}
        with open(p) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                kind = r.get("record")
                if kind == "header":
                    run["header"] = r
                elif kind == "solve":
                    run["solves"].append(r)
                elif kind == "batch":
                    run["batches"][r["batch_id"]] = r
                elif kind == "footer":
                    run["footer"] = r
        if run["header"]:
            runs.append(run)
        else:
            print(f"warning: {p} has no header record, skipped", file=sys.stderr)
    return merge_shards(runs)


def merge_shards(runs):
    """Processes that ran side by side (scripts/run_parallel.sh) become one run whose
    solves share a batch lasting from the first start to the last end."""
    out, groups = [], defaultdict(list)
    for run in runs:
        h = run["header"]
        if int(h.get("nshards", 1)) > 1:
            groups[(h.get("arm"), h.get("variant"), h.get("case"), h.get("workload"), h.get("repeat", 0))].append(run)
        else:
            out.append(run)
    for key, shards in groups.items():
        n = int(shards[0]["header"]["nshards"])
        if len(shards) != n or any("t_last_end_epoch" not in r["footer"] for r in shards):
            print(f"warning: {key} has {len(shards)} of {n} complete shards, skipped", file=sys.stderr)
            continue
        wall = max(r["footer"]["t_last_end_epoch"] for r in shards) - min(r["footer"]["t_first_start_epoch"] for r in shards)
        head = dict(shards[0]["header"], mode=f"parallel-{n}")
        solves = [dict(s, batch_id="parallel") for r in shards for s in r["solves"]]
        out.append({"path": shards[0]["path"], "header": head, "solves": solves,
                    "batches": {"parallel": {"batch_id": "parallel", "t_wall": wall}},
                    "footer": {"t_run_wall": wall, "t_warmup": max(r["footer"].get("t_warmup", 0.0) for r in shards)}})
    return out


def quartiles(xs):
    if not xs:
        return (float("nan"),) * 3
    if len(xs) == 1:
        return (xs[0],) * 3
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return q[0], q[1], q[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True)
    ap.add_argument("--verified", required=True, nargs="+")
    ap.add_argument("--out", default="report.md")
    args = ap.parse_args()

    with open(os.path.join(args.instances, "manifest.json")) as f:
        manifest = json.load(f)
    tiers = manifest["tiers"]
    rel_tol = tiers["obj_rel_tol"]
    workload_of = {i["id"]: i["workload"] for i in manifest["instances"]}
    case_of = {i["id"]: i["case"] for i in manifest["instances"]}
    runs = load(args.verified)

    # best verified objective per instance and tier, over every arm present
    best = {t: defaultdict(lambda: float("inf")) for t in ("tight", "loose")}
    for run in runs:
        for s in run["solves"]:
            v = s.get("verify", {})
            for t in ("tight", "loose"):
                if v.get("ok_" + t):
                    best[t][s["instance"]] = min(best[t][s["instance"]], v["objective"])

    def counts(s, t):
        v = s.get("verify", {})
        if not v.get("ok_" + t):
            return False
        b = best[t][s["instance"]]
        return v["objective"] <= b + rel_tol * max(1.0, abs(b))

    rows = []
    for run in runs:
        h = run["header"]
        groups = defaultdict(list)
        for s in run["solves"]:
            groups[(case_of.get(s["instance"], "?"), workload_of.get(s["instance"], "?"))].append(s)
        for (case, wl), solves in sorted(groups.items()):
            row = {"case": case, "workload": wl, "arm": h.get("arm", "?"), "variant": h.get("variant", ""),
                   "mode": h.get("mode", "sequential"), "precision": h.get("precision", "?"),
                   "start": h.get("start", "?"), "repeat": h.get("repeat", 0), "n": len(solves),
                   "reported": sum(bool(s.get("reported_success")) for s in solves)}
            for t in ("tight", "loose"):
                good = [s for s in solves if counts(s, t)]
                row["verified_" + t] = sum(bool(s.get("verify", {}).get("ok_" + t)) for s in solves)
                row["counted_" + t] = len(good)
                batch_ids = {s.get("batch_id") for s in solves if s.get("batch_id") is not None}
                if batch_ids:
                    # a batch must hold one case and workload; its whole wall time is charged here
                    wall = sum(run["batches"][b]["t_wall"] for b in batch_ids if b in run["batches"])
                else:
                    wall = sum(s.get("t_solve") or 0.0 for s in solves)
                row["solve_seconds"] = wall
                row["tp_" + t] = len(good) / wall if wall > 0 else float("nan")
            setup = sum((s.get("t_setup") or 0.0) + (s.get("t_extract") or 0.0) for s in solves)
            # for processes run side by side the wall time already contains setup and extraction
            row["e2e_seconds"] = row["solve_seconds"] + (0.0 if row["mode"].startswith("parallel") else setup)
            row["tp_e2e_tight"] = row["counted_tight"] / row["e2e_seconds"] if row["e2e_seconds"] > 0 else float("nan")
            ts = [s["t_solve"] for s in solves if s.get("t_solve") is not None]
            row["q1"], row["median"], row["q3"] = quartiles(ts)
            false_ok = sum(bool(s.get("reported_success")) and not s.get("verify", {}).get("ok_loose") for s in solves)
            row["reported_but_unverified"] = false_ok
            worst = [s["verify"]["worst"] for s in solves if s.get("verify", {}).get("checked")
                     and s["verify"].get("finite", True) and s["verify"]["worst"] != float("inf")]
            row["max_violation"] = max(worst) if worst else float("nan")
            rows.append(row)

    # collapse repeats: median throughput, range shown
    key = lambda r: (r["workload"], r["case"], r["arm"], r["variant"], r["mode"], r["precision"], r["start"])
    merged = defaultdict(list)
    for r in rows:
        merged[key(r)].append(r)

    out = [f"# AC-OPF benchmark report: {manifest['suite']['name']}", "",
           f"Verifier tiers: tight {tiers['tight']:g}, loose {tiers['loose']:g} (per unit, radians). "
           f"Objective tolerance {rel_tol:g} relative to the best verified objective per instance.", "",
           "A solve counts only if the neutral verifier accepts it and its objective matches the best verified one. "
           "Throughput is counted solves per second of solver time; `e2e` adds per-instance setup and extraction.", ""]
    for wl in sorted({k[0] for k in merged}):
        out += [f"## Workload {wl}", "",
                "| case | arm | variant | mode | start | n | reported | counted (tight) | counted (loose) | "
                "solves/s (tight) | range over repeats | solves/s (loose) | solves/s e2e | median s/solve [IQR] | "
                "reported, not verified | max violation |",
                "|---|---|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|---:|---:|"]
        for k in sorted(k for k in merged if k[0] == wl):
            rs = merged[k]
            r = sorted(rs, key=lambda x: x["tp_tight"] if x["tp_tight"] == x["tp_tight"] else -1)[len(rs) // 2]
            tps = [x["tp_tight"] for x in rs if x["tp_tight"] == x["tp_tight"]]
            rng = f"{min(tps):.3g}–{max(tps):.3g} ({len(rs)})" if tps else "n/a"
            med = "n/a (batch)" if r["median"] != r["median"] else f"{r['median']:.3g} [{r['q1']:.3g}, {r['q3']:.3g}]"
            out.append(f"| {k[1]} | {k[2]} | {k[3]} | {k[4]} | {k[6]} | {r['n']} | {r['reported']} | "
                       f"{r['counted_tight']} | {r['counted_loose']} | {r['tp_tight']:.4g} | {rng} | "
                       f"{r['tp_loose']:.4g} | {r['tp_e2e_tight']:.4g} | {med} | "
                       f"{r['reported_but_unverified']} | {r['max_violation']:.2e} |")
        out.append("")

    # instances nobody solved, and objective disagreements between verified arms
    all_ids = {s["instance"] for run in runs for s in run["solves"]}
    unsolved = sorted(i for i in all_ids if best["loose"][i] == float("inf"))
    out += ["## Cross-arm checks", "",
            f"- Instances attempted by at least one arm: {len(all_ids)}.",
            f"- Instances no arm solved at the loose tier: {len(unsolved)}" + (f" ({', '.join(unsolved[:10])}{' ...' if len(unsolved) > 10 else ''})." if unsolved else "."),
            ]
    gaps = defaultdict(list)
    for run in runs:
        arm = run["header"].get("arm", "?") + "/" + run["header"].get("variant", "")
        for s in run["solves"]:
            v = s.get("verify", {})
            if v.get("ok_tight"):
                b = best["tight"][s["instance"]]
                gaps[arm].append((v["objective"] - b) / max(1.0, abs(b)))
    for arm, g in sorted(gaps.items()):
        out.append(f"- {arm}: largest objective gap to the best verified solution {max(g):.2e} over {len(g)} tight-verified solves.")
    out += ["", "## Runs", ""]
    for run in runs:
        h, ft = run["header"], run["footer"]
        out.append(f"- `{os.path.basename(run['path'])}`: arm {h.get('arm')}/{h.get('variant', '')}, "
                   f"{h.get('case')} {h.get('workload')}, repeat {h.get('repeat', 0)}, tol {h.get('solver_tol')}, "
                   f"warm-up {ft.get('t_warmup', float('nan')):.3g} s, run wall {ft.get('t_run_wall', float('nan')):.4g} s, "
                   f"env {json.dumps(h.get('env', {}))[:300]}")
    with open(args.out, "w") as f:
        f.write("\n".join(out) + "\n")
    print(f"wrote {args.out} ({len(rows)} result groups from {len(runs)} runs)")


if __name__ == "__main__":
    main()
