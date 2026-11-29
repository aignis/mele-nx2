"""Seal C journal into T897 manifest, offline after the process is stopped."""
import argparse
import hashlib
import json
from pathlib import Path

def finalize(case):
    case=Path(case)
    journal=case/"capture.journal"
    if journal.stat().st_size>4*1024*1024: raise ValueError("journal limit")
    rows=[json.loads(x) for x in journal.read_text().splitlines()]
    if not rows or rows[0].get("schema")!="t899-journal-v1": raise ValueError("missing config")
    if any(x["type"]=="reject" for x in rows): raise ValueError("producer rejected capture")
    if not rows or rows[-1]["type"]!="seal": raise ValueError("missing producer seal")
    seal=rows[-1]
    if seal["flips"]!=150 or seal["checkpoints"]!=2: raise ValueError("incomplete producer")
    events=[{k:v for k,v in x.items() if k!="type"} for x in rows if x["type"]=="event"]
    if len(events)!=seal["events"] or len(events)>8192: raise ValueError("event count")
    blobs=[]
    for event in events:
        blobs.extend(event.get("buffers",[]))
        if event["kind"]=="input": blobs.extend([event["request"],event["response"]])
    total=0
    for b in blobs:
        relative=Path(b["path"]);p=(case/relative).resolve()
        if relative.is_absolute() or not p.is_relative_to((case/"snapshots").resolve()):
            raise ValueError("invalid snapshot path")
        if type(b["size"]) is not int or not 0<=b["size"]<=1024*1024:
            raise ValueError("snapshot size limit")
        with p.open("rb") as f: data=f.read(b["size"]+1)
        if len(data)!=b["size"]: raise ValueError("snapshot size")
        b["sha256"]=hashlib.sha256(data).hexdigest();total+=len(data)
    files=list((case/"snapshots").iterdir())
    if len(files)!=seal["files"] or len(files)>4096 or total!=seal["bytes"] or total>32*1024*1024:
        raise ValueError("snapshot inventory/byte limit")
    result=dict(schema="t897-capture-v1",complete=True,events=events,
        input_calls_observed=seal["inputs"],
        log_sha256=hashlib.sha256((case/"qemu.log").read_bytes()).hexdigest(),
        diagnostics=dict(producer="T899",journal_sha256=hashlib.sha256(journal.read_bytes()).hexdigest(),
            limits=dict(per_buffer=1024*1024,total=32*1024*1024,files=4096,events=8192),
            stability="two immediate reads equal; not proof against all concurrent mutation",
            retained_attempts="all observed returns retained; none normalized away"))
    output=case/"capture.json"
    with output.open("x") as f: json.dump(result,f,indent=2);f.write("\n")
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("case",type=Path);a=p.parse_args()
    result=finalize(a.case);print(json.dumps(dict(events=len(result["events"]),complete=True)))
