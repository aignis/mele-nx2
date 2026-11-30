"""Offline bounded capture gate. No capture hooks, memory reader or CPU claims."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"tools"))
from submit_signature import signature, Rejected, VERSION

MAX_BUFFER = 1024*1024
MAX_CAPTURE = 32*1024*1024
FIELDS = re.compile(r"(\w+)=([^\s]+)")
LIMITS = ["Referenced shader/index/vertex/texture and other resource bytes are not covered.",
          "Matching commands and logical checkpoints do not certify identical CPU workload.",
          "No GPU execution, wall-to-CPU conversion or gain is established."]

def digest(data): return hashlib.sha256(data).hexdigest()

def snapshot(root, row, budget):
    relative = Path(row["path"])
    path = (root/relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root.resolve()):
        raise Rejected("snapshot escapes capture directory")
    size = row["size"]
    if type(size) is not int or not 0 <= size <= MAX_BUFFER:
        raise Rejected("snapshot exceeds bounded buffer limit")
    if row.get("stable") is not True: raise Rejected("unstable/unaccredited snapshot")
    budget[0] += size
    if budget[0] > MAX_CAPTURE: raise Rejected("capture exceeds bounded total")
    with path.open("rb") as f: data = f.read(size+1)
    if len(data) != size or digest(data) != row["sha256"]:
        raise Rejected("snapshot truncated/changed/hash mismatch")
    return data

def load(case):
    case = Path(case)
    manifest = json.loads((case/"capture.json").read_text())
    log_bytes = (case/"qemu.log").read_bytes()
    if manifest["schema"] != "t897-capture-v1" or manifest["log_sha256"] != digest(log_bytes):
        raise Rejected("wrong schema or log identity")
    if manifest.get("complete") is not True:
        raise Rejected("incomplete capture")
    text = log_bytes.decode(errors="replace")
    roles = set()
    progress = []
    for line in text.splitlines():
        fields = dict(FIELDS.findall(line))
        if line.startswith("T84_ROLE ") and fields.get("role") == "guest" and fields.get("slot") == "-1":
            roles.add(int(fields["tid"]))
    if len(roles) != 1: raise Rejected("principal identity missing/ambiguous")
    main_tid = next(iter(roles))
    for line in text.splitlines():
        if not line.startswith("T886_MAIN_PROGRESS "): continue
        f = dict(FIELDS.findall(line))
        if int(f["tid"]) != main_tid or int(f["slot"]) != -1:
            raise Rejected("progress belongs to emitter/other thread")
        progress.append(dict(flip=int(f["flip"]), blocks=int(f["blocks"]),
                             checkpoint=f["checkpoint"]))
    if [p["flip"] for p in progress] != [30,150]:
        raise Rejected("principal boundary progress missing/duplicated")
    if progress[1]["blocks"] <= progress[0]["blocks"]:
        raise Rejected("principal has no accredited progress")
    # Blocks are diagnostics; stable semantic checkpoint IDs are compared.
    logical_progress = [(p["flip"],p["checkpoint"]) for p in progress]
    budget = [0]; events = []; submits = []; flips = []
    for index, event in enumerate(manifest["events"], 1):
        if event["seq"] != index: raise Rejected("event gap/reordering")
        kind = event["kind"]
        if kind == "submit":
            if event["id"] != len(submits)+1: raise Rejected("submit gap")
            buffers = event["buffers"]
            if not buffers or len(buffers)%2: raise Rejected("missing DCB/CCB pair")
            if [b["lane"] for b in buffers] != ["DCB","CCB"]*(len(buffers)//2):
                raise Rejected("wrong API buffer/lane order")
            loaded = [dict(lane=b["lane"],size=b["size"],
                           data=snapshot(case,b,budget)) for b in buffers]
            result = signature([loaded])
            submits.append(dict(id=event["id"],name=event["name"],
                                result=event["result"],version=result["version"],
                                sha256=result["sha256"],work=result["work"]))
            events.append(dict(kind=kind,submit=submits[-1]))
        elif kind == "input":
            # Complete request/output bytes, even if unchanged or no buttons.
            request = snapshot(case,event["request"],budget)
            response = snapshot(case,event["response"],budget)
            events.append(dict(kind=kind,name=event["name"],result=event["result"],
                               request=digest(request),response=digest(response)))
        elif kind == "flip":
            flips.append(event["id"])
            events.append(dict(kind=kind,id=event["id"],result=event["result"]))
        else: raise Rejected("unknown semantic event")
    if flips != list(range(1,151)) or not submits:
        raise Rejected("incomplete flips/submits")
    if manifest.get("input_calls_observed") != sum(e["kind"]=="input" for e in events):
        raise Rejected("input coverage missing")
    return dict(events=events,submits=submits,logical_progress=logical_progress,
                diagnostics=dict(main_tid=main_tid,progress=progress,
                                 counters=manifest.get("diagnostics",{})),
                captured_bytes=budget[0],version=VERSION)

def compare(left, right):
    try:
        a,b = load(left),load(right)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        return dict(status="BLOCKED_CAPTURE",error=str(exc),limits=LIMITS)
    checks = dict(ordered_events=a["events"]==b["events"],
                  per_submit=a["submits"]==b["submits"],
                  principal_checkpoints=a["logical_progress"]==b["logical_progress"])
    return dict(status="MATCHED_OBSERVED_SCOPE" if all(checks.values()) else "MISMATCH",
                checks=checks,version=VERSION,limits=LIMITS,
                diagnostics=[a["diagnostics"],b["diagnostics"]],
                captured_bytes=[a["captured_bytes"],b["captured_bytes"]],
                resource_coverage="not_certified",cpu_work_equivalence="not_certified")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("left",type=Path);p.add_argument("right",type=Path)
    a=p.parse_args();report=compare(a.left,a.right)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report["status"]=="MATCHED_OBSERVED_SCOPE" else 1)
