"""MATPOWER case I/O, canonicalization and AC evaluation shared by the suite's tools.

Neutral on purpose: numpy only, no solver, no power-systems package. Every arm's
solutions are judged by the functions in this file.
"""
import hashlib
import math
import re

import numpy as np

# 0-based column indices (MATPOWER case format, version 2)
BUS_I, BUS_TYPE, PD, QD, GS, BS, BUS_AREA, VM, VA, BASE_KV, ZONE, VMAX, VMIN = range(13)
GEN_BUS, PG, QG, QMAX, QMIN, VG, MBASE, GEN_STATUS, PMAX, PMIN = range(10)
F_BUS, T_BUS, BR_R, BR_X, BR_B, RATE_A, RATE_B, RATE_C, TAP, SHIFT, BR_STATUS, ANGMIN, ANGMAX = range(13)

_NUM = re.compile(r"[-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?|Inf|inf|NaN|nan)")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def seed_from(text):
    """Seed derived from a declared string, as int(sha256(text)[:8], 16)."""
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)


def _matrix(text, name):
    m = re.search(r"^mpc\." + name + r"\s*=\s*\[(.*?)\]\s*;", text, re.S | re.M)
    if m is None:
        return None
    rows = []
    for line in m.group(1).split("\n"):
        line = line.split("%", 1)[0]
        for part in line.split(";"):
            vals = _NUM.findall(part)
            if vals:
                rows.append([float(v) for v in vals])
    if not rows:
        return np.zeros((0, 0))
    width = {len(r) for r in rows}
    if len(width) != 1:
        raise ValueError(f"mpc.{name}: rows of unequal length {sorted(width)}")
    return np.array(rows, dtype=float)


def load_m(path):
    """Read baseMVA, bus, gen, branch and gencost from a MATPOWER .m file."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    m = re.search(r"^mpc\.baseMVA\s*=\s*([-+0-9.eE]+)\s*;", text, re.M)
    if m is None:
        raise ValueError("mpc.baseMVA not found")
    case = {"baseMVA": float(m.group(1))}
    for name in ("bus", "gen", "branch", "gencost"):
        mat = _matrix(text, name)
        if mat is None:
            raise ValueError(f"mpc.{name} not found in {path}")
        case[name] = mat
    return case


# ----------------------------------------------------------------------------
# Canonical form: the model contract of BENCHMARK_PROTOCOL.md, section 2
# ----------------------------------------------------------------------------

def canonicalize(src, angle_cap_deg=60.0):
    """Return (canonical case, log). Raises ValueError where the contract cannot be met."""
    log = {}
    base = src["baseMVA"]
    bus = src["bus"][:, :13].copy()
    gen = src["gen"][:, :10].copy()
    branch = src["branch"][:, :13].copy()
    gencost = src["gencost"].copy()
    if len(gencost) not in (len(gen), 2 * len(gen)):
        raise ValueError("gencost has neither ng nor 2*ng rows")
    gencost = gencost[: len(gen)]

    # 1. in-service elements only
    keep_bus = bus[:, BUS_TYPE] != 4
    log["isolated_buses_dropped"] = int((~keep_bus).sum())
    live = set(bus[keep_bus, BUS_I].astype(int))
    keep_gen = (gen[:, GEN_STATUS] > 0) & np.isin(gen[:, GEN_BUS].astype(int), list(live))
    keep_br = (branch[:, BR_STATUS] == 1) & np.isin(branch[:, F_BUS].astype(int), list(live)) \
        & np.isin(branch[:, T_BUS].astype(int), list(live))
    log["gens_dropped"] = int((~keep_gen).sum())
    log["branches_dropped"] = int((~keep_br).sum())
    bus, gen, branch, gencost = bus[keep_bus], gen[keep_gen], branch[keep_br], gencost[keep_gen]

    # 2. one connected island
    ncomp, _ = components(bus, branch)
    if ncomp != 1:
        raise ValueError(f"case has {ncomp} electrical islands after filtering; the contract needs one")

    # 3. polynomial cost, at most quadratic, written as c2 c1 c0
    if not np.all(gencost[:, 0] == 2):
        raise ValueError("gencost has piecewise-linear rows; the contract needs polynomial costs")
    ncost = gencost[:, 3].astype(int)
    if ncost.max() > 3:
        raise ValueError("gencost polynomial of degree > 2")
    coef = np.zeros((len(gen), 3))
    for i, n in enumerate(ncost):
        coef[i, 3 - n:] = gencost[i, 4:4 + n]
    gencost = np.column_stack([np.full(len(gen), 2.0), np.zeros(len(gen)), np.zeros(len(gen)),
                               np.full(len(gen), 3.0), coef])

    # 4. exactly one reference bus
    gen_buses = set(gen[:, GEN_BUS].astype(int))
    refs = [int(b) for b in bus[bus[:, BUS_TYPE] == 3, BUS_I] if int(b) in gen_buses]
    if refs:
        ref = refs[0]
    else:
        ref = int(gen[np.argmax(gen[:, PMAX]), GEN_BUS])
    log["reference_bus"] = ref
    log["reference_buses_in_source"] = int((bus[:, BUS_TYPE] == 3).sum())
    for row in bus:
        b = int(row[BUS_I])
        row[BUS_TYPE] = 3 if b == ref else (2 if b in gen_buses else 1)

    # 5. taps: 0 means 1
    zero_tap = branch[:, TAP] == 0
    branch[zero_tap, TAP] = 1.0
    log["taps_set_to_one"] = int(zero_tap.sum())

    # 6. angle-difference limits made explicit and capped
    amin, amax = branch[:, ANGMIN].copy(), branch[:, ANGMAX].copy()
    open_ = (amin == 0) & (amax == 0)
    amin[open_], amax[open_] = -angle_cap_deg, angle_cap_deg
    new_min, new_max = np.maximum(amin, -angle_cap_deg), np.minimum(amax, angle_cap_deg)
    log["angle_limits_opened_to_cap"] = int(open_.sum())
    log["angle_limits_capped"] = int(((new_min != amin) | (new_max != amax)).sum())
    branch[:, ANGMIN], branch[:, ANGMAX] = new_min, new_max

    # 7. missing ratings replaced by the limit the voltage and angle bounds imply
    vmax = dict(zip(bus[:, BUS_I].astype(int), bus[:, VMAX]))
    missing = branch[:, RATE_A] <= 0
    for k in np.where(missing)[0]:
        r, x = branch[k, BR_R], branch[k, BR_X]
        ymag = 0.0 if r == 0 and x == 0 else 1.0 / math.hypot(r, x)
        vf, vt = vmax[int(branch[k, F_BUS])], vmax[int(branch[k, T_BUS])]
        th = math.radians(max(abs(branch[k, ANGMIN]), abs(branch[k, ANGMAX])))
        cmax = math.sqrt(vf * vf + vt * vt - 2 * vf * vt * math.cos(th))
        branch[k, RATE_A] = math.ceil(ymag * max(vf, vt) * cmax * base * 100) / 100
    log["ratings_filled"] = int(missing.sum())
    branch[:, RATE_B] = branch[:, RATE_A]
    branch[:, RATE_C] = branch[:, RATE_A]

    # 8. no operating point travels in the file
    bus[:, VM], bus[:, VA] = 1.0, 0.0
    gen[:, PG], gen[:, QG], gen[:, VG], gen[:, GEN_STATUS] = 0.0, 0.0, 1.0, 1.0
    branch[:, BR_STATUS] = 1.0

    if np.any(gen[:, PMAX] < gen[:, PMIN]) or np.any(gen[:, QMAX] < gen[:, QMIN]):
        raise ValueError("a generator has max < min")
    if not np.all(np.isfinite(branch[:, [BR_R, BR_X, BR_B, RATE_A, TAP, SHIFT]])):
        raise ValueError("non-finite branch data")
    return {"baseMVA": base, "bus": bus, "gen": gen, "branch": branch, "gencost": gencost}, log


def components(bus, branch):
    """Number of connected components and a label per bus row (union-find)."""
    idx = {int(b): i for i, b in enumerate(bus[:, BUS_I])}
    parent = list(range(len(bus)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f, t in zip(branch[:, F_BUS].astype(int), branch[:, T_BUS].astype(int)):
        ra, rb = find(idx[f]), find(idx[t])
        if ra != rb:
            parent[ra] = rb
    labels = [find(i) for i in range(len(bus))]
    return len(set(labels)), labels


_INT_COLS = {
    "bus": {BUS_I, BUS_TYPE, BUS_AREA, ZONE},
    "gen": {GEN_BUS, GEN_STATUS},
    "branch": {F_BUS, T_BUS, BR_STATUS},
    "gencost": {0, 3},
}
_HEAD = {
    "bus": "%\tbus_i\ttype\tPd\tQd\tGs\tBs\tarea\tVm\tVa\tbaseKV\tzone\tVmax\tVmin",
    "gen": "%\tbus\tPg\tQg\tQmax\tQmin\tVg\tmBase\tstatus\tPmax\tPmin",
    "branch": "%\tfbus\ttbus\tr\tx\tb\trateA\trateB\trateC\tratio\tangle\tstatus\tangmin\tangmax",
    "gencost": "%\t2\tstartup\tshutdown\tn\tc(n-1)\t...\tc0",
}


def _fmt(v, as_int):
    if as_int:
        return str(int(round(v)))
    s = repr(float(v))          # shortest text that round-trips the double
    return s


def write_m(path, case, name):
    """Write a canonical case in the layout of PGLib-OPF files (integers as integers,
    floats as round-trip text), which the strict parsers accept."""
    out = ["%% MATPOWER Case Format : Version 2", f"function mpc = {name}",
           "mpc.version = '2';", f"mpc.baseMVA = {_fmt(case['baseMVA'], False)};", ""]
    for key in ("bus", "gen", "branch", "gencost"):
        out += [f"%% {key} data", _HEAD[key], f"mpc.{key} = ["]
        ints = _INT_COLS[key]
        for row in case[key]:
            out.append("\t" + "\t ".join(_fmt(v, j in ints) for j, v in enumerate(row)) + ";")
        out += ["];", ""]
    with open(path, "w", newline="\n") as f:
        f.write("\n".join(out))


# ----------------------------------------------------------------------------
# AC evaluation of a candidate solution (per unit, radians)
# ----------------------------------------------------------------------------

def evaluate(case, vm, va, pg, qg):
    """Largest violation of each group of the model contract at (vm, va, pg, qg), in
    per unit and radians, plus the objective in $/h. Arrays are in file order."""
    base = case["baseMVA"]
    bus, gen, br, gc = case["bus"], case["gen"], case["branch"], case["gencost"]
    nb, ng = len(bus), len(gen)
    vm, va, pg, qg = (np.asarray(a, dtype=float) for a in (vm, va, pg, qg))
    if vm.shape != (nb,) or va.shape != (nb,) or pg.shape != (ng,) or qg.shape != (ng,):
        raise ValueError(f"solution shape mismatch: expected {nb} buses and {ng} generators")
    if not all(np.all(np.isfinite(a)) for a in (vm, va, pg, qg)):
        return {"finite": False}
    idx = {int(b): i for i, b in enumerate(bus[:, BUS_I])}
    f = np.array([idx[int(b)] for b in br[:, F_BUS]])
    t = np.array([idx[int(b)] for b in br[:, T_BUS]])
    g = np.array([idx[int(b)] for b in gen[:, GEN_BUS]])

    V = vm * np.exp(1j * va)
    ys = 1.0 / (br[:, BR_R] + 1j * br[:, BR_X])
    tap = br[:, TAP] * np.exp(1j * np.radians(br[:, SHIFT]))
    ytt = ys + 0.5j * br[:, BR_B]
    yff = ytt / (tap * np.conj(tap))
    yft = -ys / np.conj(tap)
    ytf = -ys / tap
    sf = V[f] * np.conj(yff * V[f] + yft * V[t])
    st = V[t] * np.conj(ytf * V[f] + ytt * V[t])

    net = np.zeros(nb, dtype=complex)
    np.add.at(net, f, sf)
    np.add.at(net, t, st)
    net += vm ** 2 * (bus[:, GS] - 1j * bus[:, BS]) / base      # shunts are admittances
    inj = np.zeros(nb, dtype=complex)
    np.add.at(inj, g, pg + 1j * qg)
    mis = inj - (bus[:, PD] + 1j * bus[:, QD]) / base - net

    def viol(x, lo, hi):
        return float(np.max(np.maximum(np.maximum(lo - x, x - hi), 0.0), initial=0.0))

    rate = br[:, RATE_A] / base
    dth = va[f] - va[t]
    pmw = pg * base
    return {
        "finite": True,
        "p_balance": float(np.max(np.abs(mis.real), initial=0.0)),
        "q_balance": float(np.max(np.abs(mis.imag), initial=0.0)),
        "voltage": viol(vm, bus[:, VMIN], bus[:, VMAX]),
        "p_gen": viol(pg, gen[:, PMIN] / base, gen[:, PMAX] / base),
        "q_gen": viol(qg, gen[:, QMIN] / base, gen[:, QMAX] / base),
        "thermal": float(np.max(np.maximum(np.maximum(np.abs(sf), np.abs(st)) - rate, 0.0), initial=0.0)),
        "angle": viol(dth, np.radians(br[:, ANGMIN]), np.radians(br[:, ANGMAX])),
        "objective": float(np.sum(gc[:, 4] * pmw ** 2 + gc[:, 5] * pmw + gc[:, 6])),
        "flows": (sf, st),
    }


VIOLATION_KEYS = ("p_balance", "q_balance", "voltage", "p_gen", "q_gen", "thermal", "angle")


def worst(ev):
    return max(ev[k] for k in VIOLATION_KEYS) if ev.get("finite") else float("inf")
