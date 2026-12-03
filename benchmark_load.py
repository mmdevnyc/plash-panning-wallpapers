#!/usr/bin/env python3
"""
Live Walls — macOS System Load Benchmark
Samples live CPU (%) and Memory (MB) for Plash and its WebKit helper processes
using macOS `top` so different branches/versions can be compared deterministically.

Usage:
  ./benchmark_load.py                  # 10 samples at 1s intervals (default)
  ./benchmark_load.py -n 20 -s 1       # 20 samples at 1s intervals
  ./benchmark_load.py --json out.json  # Save structured comparison report
"""

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def get_git_info(repo_dir=BASE_DIR):
    """Return current git branch and short commit SHA for version comparison."""
    def _run(args):
        res = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
        )
        return res.stdout.strip() if res.returncode == 0 else "unknown"

    return {
        "branch": _run(["rev-parse", "--abbrev-ref", "HEAD"]),
        "commit": _run(["rev-parse", "--short", "HEAD"]),
    }


def get_plash_pids():
    """Find running Plash and WebKit helper PIDs and their full role names."""
    res = subprocess.run(
        ["ps", "-axo", "pid=,comm="],
        capture_output=True,
        text=True,
        check=True,
    )
    targets = {}
    for line in res.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        pid_str, comm = parts
        if not pid_str.isdigit():
            continue
        pid = int(pid_str)
        base = os.path.basename(comm)
        if base == "Plash" or "WebKit" in comm:
            targets[pid] = base
    return targets


def parse_mem_mb(mem_str):
    """Convert macOS `top` MEM strings (e.g. '149M+', '1.2G', '512K') to MB."""
    clean = mem_str.strip().rstrip("+-")
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([KMGTP]?)$", clean, re.IGNORECASE)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = m.group(2).upper()
    if unit == "K":
        return val / 1024.0
    if unit == "G":
        return val * 1024.0
    if unit == "T":
        return val * 1024.0 * 1024.0
    return val


def parse_top_samples(top_output, pid_roles):
    """
    Parse `top -l N -s S -stats pid,cpu,mem` output into per-PID sample lists.
    Skips the very first sample block because macOS `top` reports 0.0% on tick 1.
    """
    samples_by_pid = {pid: [] for pid in pid_roles}
    blocks = top_output.split("Processes:")
    # blocks[0] is empty before first "Processes:", blocks[1] is tick 1 (skip)
    valid_blocks = blocks[2:] if len(blocks) > 2 else blocks[1:]

    row_re = re.compile(r"^\s*(\d+)\s+([0-9]+(?:\.[0-9]+)?)\s+([0-9.]+[KMGTP]?[+-]?)\s*$")
    for block in valid_blocks:
        for line in block.splitlines():
            m = row_re.match(line)
            if not m:
                continue
            pid = int(m.group(1))
            if pid not in samples_by_pid:
                continue
            cpu = float(m.group(2))
            mem_mb = parse_mem_mb(m.group(3))
            samples_by_pid[pid].append({"cpu": cpu, "mem_mb": mem_mb})
    return samples_by_pid


def summarize_samples(samples_by_pid, pid_roles):
    """Aggregate per-process and combined CPU/memory statistics."""
    per_process = []
    num_ticks = max((len(v) for v in samples_by_pid.values()), default=0)

    for pid, rows in sorted(samples_by_pid.items()):
        if not rows:
            continue
        cpus = [r["cpu"] for r in rows]
        mems = [r["mem_mb"] for r in rows]
        per_process.append({
            "pid": pid,
            "name": pid_roles.get(pid, str(pid)),
            "samples": len(rows),
            "cpu_mean": round(statistics.mean(cpus), 2),
            "cpu_median": round(statistics.median(cpus), 2),
            "cpu_min": round(min(cpus), 2),
            "cpu_max": round(max(cpus), 2),
            "mem_mean_mb": round(statistics.mean(mems), 1),
        })

    # Compute per-tick totals across active processes
    total_cpu_ticks = []
    total_mem_ticks = []
    for i in range(num_ticks):
        tick_cpu = sum(rows[i]["cpu"] for rows in samples_by_pid.values() if i < len(rows))
        tick_mem = sum(rows[i]["mem_mb"] for rows in samples_by_pid.values() if i < len(rows))
        total_cpu_ticks.append(tick_cpu)
        total_mem_ticks.append(tick_mem)

    # Filter out completely idle auxiliary processes (0.0% across all ticks) for cleaner display
    active_processes = [p for p in per_process if p["cpu_max"] > 0 or p["name"] == "Plash"]

    return {
        "processes": active_processes,
        "all_processes": per_process,
        "total_cpu_mean": round(statistics.mean(total_cpu_ticks), 2) if total_cpu_ticks else 0.0,
        "total_cpu_median": round(statistics.median(total_cpu_ticks), 2) if total_cpu_ticks else 0.0,
        "total_cpu_max": round(max(total_cpu_ticks), 2) if total_cpu_ticks else 0.0,
        "total_mem_mean_mb": round(statistics.mean(total_mem_ticks), 1) if total_mem_ticks else 0.0,
        "ticks_collected": num_ticks,
    }


def run_benchmark(num_samples=10, interval_sec=1, json_out=None):
    """Run live `top` sampling on Plash + WebKit processes and print a report."""
    pid_roles = get_plash_pids()
    if not pid_roles:
        print("[Error] Plash is not running. Start Plash before benchmarking.", file=sys.stderr)
        return 1

    git_info = get_git_info()
    appearance = subprocess.run(
        ["defaults", "read", "-g", "AppleInterfaceStyle"],
        capture_output=True,
        text=True,
    )
    theme = "Dark" if appearance.returncode == 0 and "Dark" in appearance.stdout else "Light"

    print(f"Benchmarking Live Walls on {git_info['branch']} ({git_info['commit']}) [{theme} Mode]")
    print(f"Collecting {num_samples} samples at {interval_sec}s interval (skipping warm-up tick)...")

    cmd = ["top", "-l", str(num_samples + 1), "-s", str(interval_sec), "-stats", "pid,cpu,mem"]
    for pid in sorted(pid_roles):
        cmd.extend(["-pid", str(pid)])

    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    samples_by_pid = parse_top_samples(res.stdout, pid_roles)
    summary = summarize_samples(samples_by_pid, pid_roles)

    print("")
    print(f"{'Process':<28} {'PID':>6} {'Mean %CPU':>10} {'Med %CPU':>10} {'Max %CPU':>10} {'Mem (MB)':>10}")
    print("-" * 78)
    for proc in summary["processes"]:
        print(
            f"{proc['name']:<28} {proc['pid']:>6} "
            f"{proc['cpu_mean']:>9.2f}% {proc['cpu_median']:>9.2f}% "
            f"{proc['cpu_max']:>9.2f}% {proc['mem_mean_mb']:>9.1f}"
        )
    print("-" * 78)
    print(
        f"{'TOTAL':<28} {'':>6} "
        f"{summary['total_cpu_mean']:>9.2f}% {summary['total_cpu_median']:>9.2f}% "
        f"{summary['total_cpu_max']:>9.2f}% {summary['total_mem_mean_mb']:>9.1f}"
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "git": git_info,
        "theme": theme,
        "interval_sec": interval_sec,
        **summary,
    }

    if json_out:
        out_path = Path(json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nSaved JSON report to {out_path}")

    return 0


def main():
    parser = argparse.ArgumentParser(description="Benchmark Plash + WebKit system load on macOS.")
    parser.add_argument("-n", "--samples", type=int, default=10, help="Number of measurement ticks (default: 10)")
    parser.add_argument("-s", "--interval", type=int, default=1, help="Seconds between ticks (default: 1)")
    parser.add_argument("--json", type=str, default=None, help="Optional path to save JSON report")
    args = parser.parse_args()
    sys.exit(run_benchmark(num_samples=args.samples, interval_sec=args.interval, json_out=args.json))


if __name__ == "__main__":
    main()
