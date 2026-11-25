#!/usr/bin/env python3
"""Summarise the offline ME1 shader inventory without copying game assets.

The inventory JSON is produced by the local shader-prep pipeline.  This tool
only reads its metadata and emits reproducible counts and a candidate list;
shader binaries remain at their original, user-owned paths.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inventory", type=Path)
    ap.add_argument("--csv", type=Path, help="write candidates absent from replay references")
    ap.add_argument("--json", type=Path, help="write the complete status summary")
    args = ap.parse_args()
    data = json.loads(args.inventory.read_text(encoding="utf-8"))
    programs = data["programs"]

    status = Counter()
    stages = Counter()
    for p in programs:
        replay = bool(p.get("referenced_in_replay"))
        disk = bool(p.get("sources"))
        capture = bool(p.get("present_in_capture_memory"))
        state = "replay" if replay else "capture" if capture else "disk_only"
        status[state] += 1
        stages[(state, p.get("stage", "?"))] += 1

    candidates = [
        {
            "index": p["i"],
            "stage": p.get("stage"),
            "length": p.get("length"),
            "sha256": p.get("sha256"),
            "source": p["sources"][0],
            "variant_status": p.get("variant_status"),
        }
        for p in programs
        if p.get("sources")
        and not p.get("referenced_in_replay")
        and not p.get("present_in_capture_memory")
    ]
    summary = {
        "input": str(args.inventory),
        "programs": len(programs),
        "status": dict(status),
        "stages": {f"{state}:{stage}": n for (state, stage), n in sorted(stages.items())},
        "candidates_absent_from_replays": candidates,
        "source_files": data.get("files", []),
    }
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            fields = ["index", "stage", "length", "sha256", "file_id", "code_offset", "footer_offset", "footer_hash", "variant_status"]
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for c in candidates:
                row = {k: c.get(k, "") for k in fields}
                row.update({k: c["source"].get(k, "") for k in ("file_id", "code_offset", "footer_offset", "footer_hash")})
                w.writerow(row)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"programs": len(programs), "status": dict(status), "candidates": len(candidates)}, sort_keys=True))
    for c in candidates:
        print(f"{c['index']} {c['stage']} {c['length']} {c['sha256']} offset={c['source']['code_offset']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
