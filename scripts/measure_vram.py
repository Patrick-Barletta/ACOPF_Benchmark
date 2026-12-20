#!/usr/bin/env python3
"""External 20 Hz GPU VRAM peak-memory wrapper for acopf-bench-v1 optional tables.
Measures peak total GPU VRAM and peak per-process compute VRAM via nvidia-smi
without modifying solver code or binaries.
"""
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def query_gpu_mem():
    """Return (total_used_mib, proc_used_mib_sum)."""
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            text=True, stderr=subprocess.DEVNULL, timeout=2.0,
        ).strip()
        tot = max((int(x.strip()) for x in out.splitlines() if x.strip().isdigit()), default=0)
    except Exception:
        tot = -1
    try:
        pout = subprocess.check_output(
            ["nvidia-smi", "--query-compute-apps=used_gpu_memory", "--format=csv,noheader,nounits"],
            text=True, stderr=subprocess.DEVNULL, timeout=2.0,
        ).strip()
        psum = sum(int(x.strip()) for x in pout.splitlines() if x.strip().isdigit())
    except Exception:
        psum = -1
    return tot, psum


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--vram-log", required=True)
    ap.add_argument("--interval", type=float, default=0.05)
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    args = ap.parse_args()
    cmd = args.cmd
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        sys.exit("measure_vram.py: missing command after --")

    base_tot, base_proc = query_gpu_mem()
    peak_tot, peak_proc = base_tot, base_proc
    n_samples = 0

    t0 = time.monotonic()
    started = datetime.now(timezone.utc).isoformat()
    proc = subprocess.Popen(cmd)
    while proc.poll() is None:
        tot, psum = query_gpu_mem()
        n_samples += 1
        if tot > peak_tot:
            peak_tot = tot
        if psum > peak_proc:
            peak_proc = psum
        time.sleep(args.interval)
    rc = proc.returncode
    dt = time.monotonic() - t0
    tot, psum = query_gpu_mem()
    if tot > peak_tot:
        peak_tot = tot
    if psum > peak_proc:
        peak_proc = psum

    rec = {
        "label": args.label,
        "started_utc": started,
        "wall_s": round(dt, 4),
        "exit_code": rc,
        "baseline_total_mib": base_tot,
        "peak_total_mib": peak_tot,
        "peak_total_gib": round(peak_tot / 1024.0, 3) if peak_tot >= 0 else None,
        "peak_compute_mib": peak_proc,
        "peak_compute_gib": round(peak_proc / 1024.0, 3) if peak_proc >= 0 else None,
        "samples": n_samples,
        "cmd": cmd,
    }
    lp = Path(args.vram_log)
    lp.parent.mkdir(parents=True, exist_ok=True)
    with lp.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"[VRAM] {args.label}: rc={rc} wall={dt:.2f}s peak_total={peak_tot} MiB ({peak_tot/1024:.2f} GiB) peak_compute={peak_proc} MiB ({peak_proc/1024:.2f} GiB)")
    sys.exit(rc)


if __name__ == "__main__":
    main()
