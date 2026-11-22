"""Compare retained intervals in immediate-sink and active-render partial logs."""
import argparse
from pathlib import Path
import re
import statistics

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("immediate", type=Path)
parser.add_argument("render", type=Path)
parser.add_argument("--first-flip", type=int, required=True)
parser.add_argument("--last-flip", type=int, required=True)
args = parser.parse_args()
for expected, path in (("immediate", args.immediate), ("render", args.render)):
    text = path.read_bytes().decode("utf-8", errors="replace")
    blocks = re.split(r"LIFT_PERF GUEST_TIMING ", text)[1:]
    if not blocks:
        raise SystemExit(f"{path}: missing GUEST_TIMING")
    block = blocks[-1]
    if not block.startswith(f"mode={expected} "):
        raise SystemExit(f"{path}: expected mode={expected}")
    rows = [dict(re.findall(r"(\w+)=(\S+)", line))
            for line in block.splitlines() if line.startswith("LIFT_PERF GUEST_FLIP ")]
    rows = [row for row in rows if args.first_flip <= int(row["flip"]) <= args.last_flip
            and int(row["interval_ns"]) > 0]
    if len(rows) < 2:
        raise SystemExit(f"{path}: fewer than two intervals in selected range")
    print(f"{expected} {path} flips={rows[0]['flip']}..{rows[-1]['flip']} samples={len(rows)}")
    for field in ("interval_ns", "outside_sink_ns", "sink_ns"):
        values = sorted(int(row[field]) / 1e6 for row in rows)
        p95 = values[min(len(values) - 1, (95 * len(values) + 99) // 100 - 1)]
        print(f"  {field} median_ms={statistics.median(values):.3f} p95_ms={p95:.3f}")
