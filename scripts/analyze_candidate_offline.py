"""Read-only extraction of explicitly selected historical log windows; no emulator changes."""
import argparse
import hashlib
import json
import re
from pathlib import Path

CASES = [
    ("run25", "out/console/run25/closed.partial", [(883, 904)]),
    ("run26", "out/console/run26-me1-ui-125208/runtime-lift-c42-toc-yield-integrated-ui-movie-gfx.partial", [(91, 122), (1018, 1039)]),
    ("F22", "out/console/f22-read-20261122-171337/runtime-lift-c42-toc-yield-local-translator-gfx.partial", [(2389, 2408)]),
    ("a869", "out/console/combined-final-read-20261123-100016/second/ME1-COMBINED-a869cb44d9001109.partial", [(1700, 1731)]),
    ("STALL", "out/console/hle-stall-active-read-20261123-115339/reread-115529-root-ME1-STALL-276b82de35b6b6dc.partial", [(1666, 1697)]),
]


def extract(root):
    results = []
    for name, rel, windows in CASES:
        raw = (root / rel).read_bytes()
        text = raw.decode("utf-8", errors="replace")
        marks = {}
        for kind, flip, wall, ticks, rc, result in re.findall(
            r"LIFT_PERF (worker_begin|worker_end|acquire_end) flip=(\d+) wall_ns=(\d+) cpu_ticks=(\d+) cpu_rc=0x([0-9a-f]+) result=0x([0-9a-f]+)", text
        ):
            key = kind, int(flip)
            value = int(wall), int(ticks), int(rc, 16), int(result, 16)
            if key in marks and marks[key] != value:
                raise ValueError(f"conflicting repeated publication: {name} {key}")
            marks[key] = value
        row = dict(name=name, path=rel, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), windows=[])
        for lo, hi in windows:
            ends = [marks[("worker_end", f)] for f in range(lo, hi + 1)]
            pairs = [(marks[("worker_begin", f)], marks[("worker_end", f)]) for f in range(lo, hi + 1)]
            assert all(v[2:] == (0, 0) for v in ends)
            deltas = [b[1] - a[1] for a, b in pairs]
            assert all(d >= 0 for d in deltas)
            row["windows"].append(dict(first=lo, last=hi, records=len(ends), intervals=hi-lo,
                elapsed_s=(ends[-1][0]-ends[0][0])/1e9,
                seconds_per_flip=(ends[-1][0]-ends[0][0])/1e9/(hi-lo),
                worker_ticks_sum=sum(deltas), worker_ticks_min=min(deltas), worker_ticks_max=max(deltas)))
        row["last_acquire_success"] = max(f for (k, f), v in marks.items() if k == "acquire_end" and v[2:] == (0, 0))
        row["first_worker_failure_in_retained_marks"] = min((f for (k, f), v in marks.items() if k == "worker_end" and v[3]), default=None)
        row["last_worker_end"] = max(f for k, f in marks if k == "worker_end")
        row["movie_summaries"] = list(dict.fromkeys(re.findall(r"LIFT_PERF MOVIE_ROUTE_SUMMARY[^\n\r]+", text)))
        row["backoff"] = list(dict.fromkeys(re.findall(r"LIFT_INCIDENT first_backoff[^\n\r]+", text)))
        row["first_failed_job_memory"] = next((line for line in text.splitlines() if "JOB_MEMORY" in line and "result=failed" in line), None)
        row["last_guest_flip"] = max((int(f) for f in re.findall(r"GUEST_FLIP flip=(\d+)", text)), default=None)
        results.append(row)
    return dict(status="OFFLINE_WINDOWS_ONLY_NOT_PRESENTATION_OR_MOVIE_FPS", cases=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(extract(args.root), indent=2) + "\n", encoding="utf-8")
