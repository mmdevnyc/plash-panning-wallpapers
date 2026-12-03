import sys
from pathlib import Path

PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import benchmark_load as bl


def test_parse_mem_mb_units():
    assert bl.parse_mem_mb("149M+") == 149.0
    assert bl.parse_mem_mb("544M-") == 544.0
    assert bl.parse_mem_mb("1.5G") == 1536.0
    assert bl.parse_mem_mb("512K") == 0.5


def test_parse_top_samples_skips_warmup_and_aggregates():
    sample_top = """
Processes: 100 total
PID   %CPU MEM
1532  0.0  140M
1547  0.0  500M
1444  0.0  40M

Processes: 100 total
PID   %CPU MEM
1532  12.0 148M+
1547  5.0  520M-
1444  3.0  40M

Processes: 100 total
PID   %CPU MEM
1532  14.0 152M
1547  7.0  540M
1444  4.0  42M
"""
    pid_roles = {
        1532: "com.apple.WebKit.GPU",
        1547: "com.apple.WebKit.WebContent",
        1444: "Plash",
    }
    parsed = bl.parse_top_samples(sample_top, pid_roles)
    assert len(parsed[1532]) == 2
    assert len(parsed[1547]) == 2
    assert len(parsed[1444]) == 2

    summary = bl.summarize_samples(parsed, pid_roles)
    assert summary["ticks_collected"] == 2
    assert summary["total_cpu_mean"] == 22.5
    assert summary["total_cpu_max"] == 25.0
    assert summary["total_mem_mean_mb"] == 721.0
