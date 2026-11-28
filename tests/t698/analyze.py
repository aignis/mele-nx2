"""Summarize raw T633 observations; no pass semantics inferred from extent."""
from pathlib import Path
from collections import Counter, defaultdict
import hashlib, json, re, sys
p=Path(sys.argv[1]); data=p.read_bytes(); records=[]; current=None
for line in data.decode(errors="replace").splitlines():
    if re.match(r"T633 sample=\d+ timestamp",line):
        current={"header":line,"attachments":[],"views":[]};records.append(current)
    elif current and "T633 sample=" in line:
        if "attachment=" in line:current["attachments"].append(line.split("attachment=")[1])
        if "vk_viewport=" in line:current["views"].append(line.split("vk_viewport=")[1])
groups=defaultdict(list)
for row in records:groups[(tuple(row["attachments"]),tuple(row["views"]))].append(row["header"])
scene=Counter()
for row in records:
    if any("guest_address=7cb68000 " in a for a in row["attachments"]):
        scene.update(re.findall(r"effective_extent=([^ ]+)"," ".join(row["views"])))
# Addresses correlate with the prior draw-state/regs audit; they are not a generic classifier.
result={"source":str(p),"sha256":hashlib.sha256(data).hexdigest(),"samples":len(records),
 "t633_lines":sum("T633" in line for line in data.decode(errors="replace").splitlines()),
 "scene_target_7cb68000_extents":dict(scene),
 "identity_evidence":["tests/t420_depth_audit/draw-state.log: geometry draws 10-15 -> 7cb68000",
 "tests/t442_color_audit/regs.log: MRT 7cb68000 + 7f408000",
 "PROGRESS.md: flip buffers 55c20000 / 56420000"],
 "groups":[{"count":len(v),"first":v[0],"last":v[-1],"attachments":k[0],"views":k[1]} for k,v in groups.items()],
 "limits":"No shaders, sampled inputs, frame ID or guest config reads in T633; target correlation is not draw-level proof. Configuration archive delivery does not establish persistent scale consumption."}
assert scene["1280.000,720.000"] and scene["1920.000,1080.000"]
print(json.dumps(result,indent=2))
