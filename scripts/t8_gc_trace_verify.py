"""Verify the 5b trace emitted by the preventive GC bank (fusion + one forced GC).

Decodes run_dir/trace.bin with tools/read_gc_trace.py (E2 envelope reader) and
checks the E3 invariants the contract promises: terminal status with final=1,
contiguous seq, a JoinOverlap fusion with absorbed-sum != coverage, creation before
logical absorption before physical VMA release (live bytes), and the LRU selector
input (LRU_UPDATE lru_tick) available and consistent before each GC decision
(the f5373220 ambiguity input).
"""
from pathlib import Path
import importlib.util
import json
import struct
import sys

project = Path(__file__).resolve().parents[1]
run_dir = Path(sys.argv[1]).resolve()
trace = run_dir / "trace.bin"

spec = importlib.util.spec_from_file_location("read_gc_trace", project / "tools/read_gc_trace.py")
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)

records = list(reader.iter_trace(trace))
events = [r for r in records if "kind" in r and r["kind"] != 0xffffff00]
statuses = [r["status"] for r in records if "status" in r]

assert statuses, "no status record"
assert statuses[-1]["final"] == 1, "no terminal status (final=1)"
seqs = sorted(r["seq"] for r in events)
assert seqs == list(range(1, len(seqs) + 1)), "non-contiguous seq: " + str(seqs[:12])
assert statuses[-1]["written"] == len(events), "status.written != decoded events"

by_kind = {}
for r in events:
    by_kind.setdefault(r["kind"], []).append(r)

# Fusion: JOIN_OVERLAP identifies absorbed buffer + replacement and both figures.
joins = by_kind.get(5, [])
assert joins, "no JOIN_OVERLAP (fusion) in trace"
join = joins[0]
new_id, new_gen, overlap_id, overlap_gen, new_addr, new_size, overlap_size = struct.unpack(
    "<IQIQQII", join["payload"])
assert overlap_size < new_size, f"absorbed {overlap_size} not < coverage {new_size}"

creates = {struct.unpack("<I", r["payload"][:4])[0]: r for r in by_kind.get(2, [])}
destroys = {struct.unpack("<I", r["payload"][:4])[0]: r for r in by_kind.get(3, [])}
assert new_id in creates and overlap_id in creates, "fusion ids missing BUFFER_CREATE"
assert overlap_id in destroys, "absorbed buffer missing physical BUFFER_DESTROY"
assert creates[new_id]["seq"] < join["seq"] < destroys[overlap_id]["seq"], \
    "order must be CREATE(new) < JOIN < DESTROY(absorbed) to observe the fusion peak"
# The test's fusion: 64 KiB inner buffer absorbed into a 128 KiB replacement.
assert new_size == 0x20000 and overlap_size == 0x10000, (hex(new_size), hex(overlap_size))

# GC: GC_BEGIN, CANDIDATE_STATE before each GC_DECISION, GC_END.
assert by_kind.get(6), "missing GC_BEGIN"
assert by_kind.get(9), "missing GC_END"
gc_begins = [struct.unpack("<II", r["payload"][:8]) for r in by_kind[6]]
decisions = by_kind.get(8, [])
candidates = by_kind.get(7, [])
assert decisions, "missing GC_DECISION"
assert candidates, "missing CANDIDATE_STATE"
for r in decisions:
    gc_id, bid, gen, decision, reason, reserved, bytes_ = struct.unpack("<IIQBBHI", r["payload"])
    assert any(struct.unpack("<II", c["payload"][:8])[1] == bid and c["seq"] < r["seq"]
               for c in candidates), f"GC_DECISION id {bid} has no prior CANDIDATE_STATE"

# f5373220: reconstruct the LRU state in seq order and check each candidate's lru_tick
# against the LRU stream (LRU_UPDATE) and creation tick seen before it. Also require
# at least one LRU_UPDATE before the first GC_DECISION (the selector input).
ordered = sorted(events, key=lambda r: r["seq"])
create_tick = {}
last_lru = {}
first_decision_seq = min(r["seq"] for r in decisions)
lru_before_first_decision = False
for r in ordered:
    if r["kind"] == 2:  # BUFFER_CREATE
        bid = struct.unpack("<I", r["payload"][:4])[0]
        create_tick[bid] = r["submit"]
        last_lru.setdefault(bid, r["submit"])
    elif r["kind"] == 4:  # LRU_UPDATE
        bid, gen, lru_tick = struct.unpack("<IQQ", r["payload"])
        last_lru[bid] = lru_tick
        if r["seq"] < first_decision_seq:
            lru_before_first_decision = True
    elif r["kind"] == 7:  # CANDIDATE_STATE
        gc_id, bid, gen, lru_tick, exclusions, _res = struct.unpack("<IIQQB3s", r["payload"])
        expected = last_lru.get(bid, create_tick.get(bid, 0))
        assert lru_tick == expected, \
            f"candidate {bid} lru_tick {lru_tick} != LRU state {expected} at seq {r['seq']}"
assert lru_before_first_decision, "no LRU_UPDATE precedes the first GC_DECISION"

result = {
    "trace_verified": True,
    "event_count": len(events),
    "status": statuses[-1],
    "kinds_present": sorted(by_kind.keys()),
    "fusion": {"new_id": new_id, "overlap_id": overlap_id, "new_size": new_size,
               "overlap_size": overlap_size},
    "gc_begins": gc_begins,
    "decision_count": len(decisions),
    "candidate_count": len(candidates),
    "lru_update_count": len(by_kind.get(4, [])),
}
(run_dir / "trace-verify.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
