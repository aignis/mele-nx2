#!/usr/bin/env python3
"""Audit run70 raw audio observations; no runtime changes or inferred scene markers.

Usage: python3 tests/run70_audio/audit.py [run_directory] [evidence.json]
The CSV and TIMING totals are cumulative snapshots, not interval measurements.
CPU ticks may overlap measured pause/sema elapsed time. Their sum is not a
partition of wall time. Residual bounds allow this overlap. Body contains io_lock
then native; native contains full/mutex waits. Never add these nested times.
"""
import collections
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

BUILD = "1d6c50a5733495e010bc8a70cc2ed32b"
RUN = "1cbbe5433ba85d5fd475e1fba011d5e2"
CSV_SHA = "64bade75052d9d554636d77d6abd99b58ddac51798908b77d5745d4901663de0"
DEFAULT = Path(f"/home/icasula/e4-ftp-nro70-build-{BUILD}/{RUN}")


def fields(line):
    return dict(re.findall(r"(\w+)=([^\s]+)", line))


def n(d, key):
    return int(d[key])


def partition_bounds(wall, cpu, wait):
    # CPU and wait use independent samples: do not assert an exact partition.
    return dict(wall_ns=wall, cpu_ns=cpu, pause_sema_elapsed_ns=wait,
                noncpu_ns=wall-cpu,
                uncovered_lower_ns=max(0, wall-cpu-wait),
                uncovered_upper_ns=min(wall-cpu, wall-wait))


def audit(root):
    manifest = json.loads((root/"manifest.sha256.json").read_text())
    assert (manifest["build_id"], manifest["run_id"]) == (BUILD, RUN)
    verified = {}
    for item in manifest["files"]:
        path = root/Path(item["local"]).name
        data = path.read_bytes()
        assert len(data) == item["local_size"] == item["remote_size"]
        assert hashlib.sha256(data).hexdigest() == item["sha256"]
        verified[path.name] = item["sha256"]
    data = (root/"audio-timing-intervals.csv").read_bytes()
    assert hashlib.sha256(data).hexdigest() == CSV_SHA
    rows = list(csv.DictReader(data.decode().splitlines()))
    records = collections.defaultdict(list)
    for line_no, line in enumerate((root/"t8-telemetry.log").read_text().splitlines(), 1):
        d = fields(line)
        if line.startswith("build="):
            assert d["build"] == BUILD and d["run"] == RUN
        for kind in ("TIMING_DETAIL", "TIMING_EVENT", "TIMING", "STATS", "CLOCK", "TIMING_EVENTS", "3D_CLOCK"):
            if f"LIFT_AUDIO_{kind} " in line:
                records[kind].append(dict(d, line=line_no))
                break
    assert len(rows) == len(records["TIMING_DETAIL"]) == 228
    for row, raw in zip(rows, records["TIMING_DETAIL"]):
        assert all(raw[k] == v for k, v in row.items()), (row, raw)
        assert row["thread_generation"] == "21" and row["generation_changes"] == "0"
        assert row["cpu_scope"] == "slot18"
    detail = {(n(d,"batch"), n(d,"op")): d for d in records["TIMING_DETAIL"]}
    totals = {(n(d,"batch"), n(d,"op")): d for d in records["TIMING"]}
    stats = {n(d,"batch"): d for d in records["STATS"]}
    batches = sorted({b for b, op in detail})
    assert batches == list(range(16, 92))
    assert set(detail) == set(totals) == {(b, op) for b in batches for op in (1,2,3)}
    unique = {}
    for d in records["TIMING_EVENT"]:
        seq = d["seq"]
        if seq in unique:
            a = {k:v for k,v in unique[seq].items() if k not in ("line", "batch", "ms")}
            z = {k:v for k,v in d.items() if k not in ("line", "batch", "ms")}
            assert a == z, seq
        else:
            unique[seq] = d
    calls = [d for d in unique.values() if d["kind"] == "call"]
    empties = [d for d in unique.values() if d["kind"] == "empty"]
    for d in calls:
        assert d["guest"] == "18" and d["thread_generation"] == "21"
        assert d["outside_cpu_valid"] == "1" and d["op"] == "1"
        assert all(d[k] == "0" for k in ("cpu_start_rc", "cpu_locked_rc", "cpu_end_rc"))
    matches = []
    for e in empties:
        t = n(e,"start_ns")
        outside = [d["seq"] for d in calls if n(d,"start_ns")-n(d,"outside_ns") <= t < n(d,"start_ns")]
        body = [d["seq"] for d in calls if n(d,"locked_ns") <= t <= n(d,"end_ns")]
        matches.append(dict(empty_seq=e["seq"], line=e["line"], outside_call_seqs=outside, body_call_seqs=body))
    call_evidence = []
    for d in calls:
        b = partition_bounds(n(d,"outside_ns"), n(d,"outside_cpu_ns"), n(d,"outside_wait_ns"))
        b.update(seq=d["seq"], line=d["line"], start_ns=n(d,"start_ns"),
                 empty_seqs=[x["empty_seq"] for x in matches if d["seq"] in x["outside_call_seqs"]])
        call_evidence.append(b)
    intervals = []
    for prev, cur in zip(batches,batches[1:]):
        dt = n(stats[cur],"ms")-n(stats[prev],"ms")
        entry = dict(from_batch=prev,to_batch=cur,wall_ms=dt,
                     underruns=n(stats[cur],"underrun")-n(stats[prev],"underrun"),operations={})
        for op in (1,2,3):
            a,z=detail[prev,op],detail[cur,op]
            ta,tz=totals[prev,op],totals[cur,op]
            delta = {k:n(z,k)-n(a,k) for k in ("outside_cpu_ns","outside_wait_ns","body_cpu_ns","body_wait_ns","io_lock_ns","io_lock_calls","outside_valid","body_valid")}
            delta.update({k:n(tz,k)-n(ta,k) for k in ("outside_ns","body_ns","native_ns","full_ns","mutex_ns","calls")})
            assert all(v >= 0 for v in delta.values())
            delta["cpu_percent_of_interval"] = 100*(delta["outside_cpu_ns"]+delta["body_cpu_ns"])/(dt*1e6)
            entry["operations"][op]=delta
        intervals.append(entry)
    aggregate = partition_bounds(sum(x["wall_ns"] for x in call_evidence),sum(x["cpu_ns"] for x in call_evidence),sum(x["pause_sema_elapsed_ns"] for x in call_evidence))
    summary = dict(csv_sha256=CSV_SHA,csv_rows=len(rows),raw_events=len(records["TIMING_EVENT"]),
                   unique_events=len(unique),unique_calls=len(calls),unique_empties=len(empties),
                   empties_in_selected_outside=sum(bool(x["outside_call_seqs"]) for x in matches),
                   empties_in_selected_body=sum(bool(x["body_call_seqs"]) for x in matches),
                   final_underruns=n(records["STATS"][-1],"underrun"),
                   timed_window_underruns=n(stats[91],"underrun")-n(stats[16],"underrun"),
                   selected_outside=aggregate,
                   cpu_range_ms=[min(n(d,"outside_cpu_ns") for d in calls)/1e6,max(n(d,"outside_cpu_ns") for d in calls)/1e6],
                   outside_range_ms=[min(n(d,"outside_ns") for d in calls)/1e6,max(n(d,"outside_ns") for d in calls)/1e6],
                   wait_range_ms=[min(n(d,"outside_wait_ns") for d in calls)/1e6,max(n(d,"outside_wait_ns") for d in calls)/1e6])
    summary["cpu_fraction_of_selected_outside"] = aggregate["cpu_ns"]/aggregate["wall_ns"]
    summary["uncovered_fraction_lower"] = aggregate["uncovered_lower_ns"]/aggregate["wall_ns"]
    summary["last_detail_ms"] = n(detail[91,1],"ms")
    summary["final_stats_ms"] = n(records["STATS"][-1],"ms")
    summary["final_push"] = [d for d in records["3D_CLOCK"] if d["op"]=="push"][-1]
    summary["matched_outside"] = partition_bounds(
        sum(x["wall_ns"] for x in call_evidence if x["empty_seqs"]),
        sum(x["cpu_ns"] for x in call_evidence if x["empty_seqs"]),
        sum(x["pause_sema_elapsed_ns"] for x in call_evidence if x["empty_seqs"]))
    # Compare CPU utilization across measured intervals, not cumulative sums.
    for label, selected in (("with_underruns",[x for x in intervals if x["underruns"]]),("without_underruns",[x for x in intervals if not x["underruns"]])):
        wall=sum(x["wall_ms"] for x in selected)
        cpu=sum(x["operations"][1]["outside_cpu_ns"] for x in selected)
        summary[label]=dict(intervals=len(selected),wall_ms=wall,underruns=sum(x["underruns"] for x in selected),bed_outside_cpu_percent=cpu/(wall*1e4))
    return dict(summary=summary,verified_raw=verified,
                observations="Pause/sema includes rescheduling and small CPU overhead; uncovered bounds do not identify scheduler vs uninstrumented blocking. Selected maxima are biased, not all underruns. No causal keyboard/video labels.",
                conclusions=[
                    "CSV 64bade75 exactly matches all 228 raw detail rows, op1/2/3; counters accumulate, 75 intervals are computed by differencing, maxima are never differenced.",
                    "All 27 retained calls are BedWrite outside on slot18/gen21 with all three CPU rc=0; 10 retained empty timestamps fall in these outside intervals, none in retained bodies. Unmatched empties cannot be assigned from missing calls.",
                    "CPU-local work is 5.08% of selected outside elapsed time; removing that cost alone does not explain 60.8-126.4 ms gaps. Global performance or contention may affect off-CPU time, but higher FPS is not demonstrated as a cure.",
                    "Measured pause/sema elapsed includes rescheduling and overlaps small CPU work; residual bounds are not a scheduler measurement. Other locks, wait paths and dependencies remain unobserved.",
                    "In detail through batch91: Push body max18.048 ms, io_lock max9.184 us total2.021 ms/18267 calls; native31.461s is inside body31.548s, full31.045s inside native. Do not sum these nested fields; zero pause/sema here does not mean no native queue wait.",
                    "144 underruns appear in 12 sample intervals; local BedWrite-outside CPU utilization is22.02% there vs25.04% in the63 intervals without underruns. This association does not demonstrate local CPU saturation or causal scene changes.",
                    "418 lines reduce to69 events (42 empties,27 calls); selected maxima and retained rings cannot account for all145 underruns. Repeated batch91 events are historical, not fresh.",
                    "Detail ends at ms61589265; final stats ms61817277 add one underrun and final Push max321.818 ms, without equivalent io_lock/CPU detail. Cannot exonerate Push/io_lock for that final event or label it gameplay.",
                    "No keyboard/video causal markers are available; session.partial has explicit IME close/finish/flip/pad records only, without an audio clock join. Do not infer scene alignment."
                ],
                recommendation="Keep functional audio, buffers and cadence. No new trace NRO by default: compare already-authorized performance candidates with existing underrun deltas and comparable user-identified passages. Investigate existing slot18 synchronization/scheduling paths on host/QEMU before a narrowly justified fix; do not change affinity/yields based solely on this residual or promise that FPS fixes cuts.",
                source_contract="3e9e0ba6: lift_audio_timing.inc lines 39-51,90-112,123-142; lift_threads.c lines 169-180,204-223,727-733",
                final_detail=[detail[91,op] for op in (1,2,3)],final_totals=[totals[91,op] for op in (1,2,3)],
                stats=records["STATS"],intervals=intervals,calls=call_evidence,empty_matches=matches,
                unique_events=list(unique.values()))


if __name__ == "__main__":
    root=Path(sys.argv[1]) if len(sys.argv)>1 else DEFAULT
    output=Path(sys.argv[2]) if len(sys.argv)>2 else Path("out/run70-audio/evidence.json")
    evidence=audit(root)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(evidence,indent=2)+"\n")
    print("PASS",json.dumps(evidence["summary"],indent=2))
    print("Evidence:",output.resolve())
