#!/usr/bin/env python3
"""Compare exact telemetry batch endpoints annotated from a screen recording.

Usage: t220_audio_windows.py t8-telemetry.log --run RUN --build BUILD
       --window nave:1:5 --window menu_idle:8:13 --window pulsacion:13:16
Choose endpoints wholly within each visible screen. Batch IDs are not seconds.
The press window must include a guest-observed edge and enough output tail.
Nonzero counters count blocks/buffers, accepted/pop_frames count frames.
Released audout buffers prove service consumption, not physical audibility.
"""
import argparse
import json
import re
from pathlib import Path


def read(path, build, run):
    batches = {}
    for line in Path(path).read_text().splitlines():
        if "LIFT_AUDIO_" not in line and "LIFT_AUDIO3D" not in line:
            continue
        fields = dict(re.findall(r"(\w+)=([^\s]+)", line))
        if fields.get("build") != build or fields.get("run") != run:
            continue
        key = int(fields["batch"])
        batch = batches.setdefault(key, [])
        batch.append(fields)
    result = {}
    for key, rows in batches.items():
        stats = [r for r in rows if "records" in r]
        if len(stats) != 1 or int(stats[0]["records"]) != len(rows):
            raise ValueError(f"incomplete/duplicate batch {key}")
        values = {}
        for row in rows:
            # Port counters are aggregated; 3D imports remain separate.
            prefix = "3d." + row["import"] + "." if "import" in row else ""
            for k, v in row.items():
                if k in {"out", "offered", "accepted", "input_nz", "pcm_nz", "accepted_nz",
                         "pop_frames", "pop_nz", "append_nz", "release_nz", "zero_frames",
                         "errors", "pad_samples", "pad_presses", "hits"} or k.startswith("drop_"):
                    values[prefix+k] = values.get(prefix+k, 0) + int(v)
        result[key] = (int(stats[0]["ms"]), values)
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("log")
    ap.add_argument("--build", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--window", action="append", required=True, help="label:first_batch:last_batch")
    a = ap.parse_args()
    batches = read(a.log, a.build, a.run)
    windows = []
    for spec in a.window:
        name, first, last = spec.split(":")
        t0, v0 = batches[int(first)]
        t1, v1 = batches[int(last)]
        if t1 <= t0:
            raise ValueError("non-increasing window")
        # Missing new fields in old logs stay absent, never become false zeros.
        delta = {k: v1.get(k, 0)-v0.get(k, 0) for k in v0.keys() | v1.keys()}
        if any(v < 0 for v in delta.values()):
            raise ValueError("counter regression")
        windows.append(dict(label=name, first_batch=int(first), last_batch=int(last),
                            start_ms=t0, end_ms=t1, delta=delta))
    print(json.dumps(dict(build=a.build, run=a.run, windows=windows), indent=2))


if __name__ == "__main__":
    main()
