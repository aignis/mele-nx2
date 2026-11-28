"""Bounded observer receipts, retaining the distinction between old and new runs."""
import argparse,json,re,hashlib,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("capture",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--t909",type=Path);a=p.parse_args()
b=json.loads((a.capture/"build/build.json").read_text())
assert hashlib.sha256(Path(b["binary"]).read_bytes()).hexdigest()==b["binary_sha256"]
result={}
for mode in ["record","replay"]:
 text=(a.capture/mode/"qemu.log").read_text();rows=[]
 assert "T911_LIMIT" not in text
 for line in text.splitlines():
  if line.startswith("T911_OBS "):
   row=dict(re.findall(r"([A-Za-z0-9_]+)=([^ ]+)",line));rows.append(row)
 guard=[x for x in rows if x["guard"]=="264bc60"]
 winner=[x for x in guard if x["api"]=="__cxa_guard_acquire" and x["phase"]=="after" and x["ret"]=="1"]
 assert len(winner)==1 and winner[0]["key"]=="main.3-2d4b0"
 frequency=[x for x in rows if x["key"]==winner[0]["key"] and x["api"]=="sceKernelGetTscFrequency"]
 assert {x["guest_ret"] for x in frequency}=={"2f904"}
 assert frequency[-1]["ret"]=="62500000"
 release=[x for x in guard if x["api"]=="__cxa_guard_release" and x["phase"]=="after"]
 assert release[0]["state"]=="1"
 result[mode]=dict(winner=winner,guard_events=guard,frequency=frequency,
  first_main4=[x for x in rows if x["key"]=="main.4-2d4b0"][:10],
  observer_records=len(rows),submits=text.count("T886_SUBMIT "),
  reject=[x for x in text.splitlines() if x.startswith("T907_REJECT")],
  bink=[x for x in text.splitlines() if ".bik" in x.lower()])
image=Path(b["image"]).read_bytes()
assert image[0x2f8ff]==0xe8
import struct
assert 0x2f904+struct.unpack_from("<i",image,0x2f900)[0]==0x1cf4cb0
maps=(Path(b["source_root"])/"out/codex-imports/final/import_map.c").read_text()
assert re.search(r"0x1cf48d0.*__cxa_guard_acquire",maps)
assert re.search(r"0x1cf48c0.*__cxa_guard_release",maps)
report=dict(status="SAME_INITIALIZER_WINNER_IN_BOUNDED_PAIR",equivalence_valid=False,
 binary=dict(path=b["binary"],sha256=b["binary_sha256"]),runs=result,
 dynamic_frequency_call=dict(guest_call="0x2f8ff",guest_return="0x2f904",guard="0x264bc60",key="main.3-2d4b0"),
 observer_limit=16384,clock_observation_first_ordinals=16,
 limitations=[
 "The T907/T910 ordinal4 failure did not recur; its historical dynamic caller remains unavailable.",
 "Same winner rules out different winner only for this instrumented pair; observations can change scheduling.",
 "Replay exhausts main.18's finite recorded stream at ordinal24389 before first submit; strict rejection retained.",
 "Clock callsite observations are bounded to early ordinals; the late exhaustion has no dynamic caller snapshot.",
 "Shared-state byte snapshots are noncoherent; API acquire result identifies winner, not snapshot ordering.",
 "Direct guest time reads remain outside replay. No complete work equivalence or CPU gain is claimed."],
 t909=json.loads(a.t909.read_text()) if a.t909 else dict(status="AWAITING_E1_ARTIFACT"))
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+chr(10))
print(json.dumps(dict(status=report["status"],winner="main.3-2d4b0",guest_call="0x2f8ff",record_submits=result["record"]["submits"],replay_submits=result["replay"]["submits"],receipt=str(a.out))))
