"""Offline T907 diagnosis; no new QEMU run or relaxed replay gate."""
import argparse,hashlib,json,re,struct,subprocess,bisect
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("capture",type=Path);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
base=a.capture;build=json.loads((base/"build/build.json").read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(build["binary"])==build["binary_sha256"]
assert sha(build["image"])==build["image_sha256"]
logs={m:(base/m/"qemu.log").read_text().splitlines() for m in ["record","replay"]}
key="main.4-2d4b0"
pattern=re.compile(r"T907_TIME key=(\S+) ordinal=(\d+) api=(\S+) ret=(\d+) bytes=(\d+)")
def events(lines):
 out={}
 for i,line in enumerate(lines):
  m=pattern.fullmatch(line)
  if m:out.setdefault(m[1],[]).append(dict(line=i+1,ordinal=int(m[2]),api=m[3],ret=int(m[4]),bytes=int(m[5])))
 return out
ev={m:events(x) for m,x in logs.items()}
prefix=ev["replay"][key]
assert len(prefix)==3 and all({k:v for k,v in x.items() if k!="line"}=={k:v for k,v in y.items() if k!="line"} for x,y in zip(prefix,ev["record"][key]))
# Validate the persisted C Record layout (LP64, 128 bytes) against text.
raw=(base/"streams"/(key+".bin")).read_bytes()
assert len(raw)%128==0
stream=[]
for i in range(4):
 row=raw[128*i:128*(i+1)];ordinal,ret,selector,size=struct.unpack_from("<QQQI",row)
 api=row[28:108].split(bytes([0]))[0].decode()
 assert ordinal==i+1 and api==ev["record"][key][i]["api"] and ret==ev["record"][key][i]["ret"]
 stream.append(dict(ordinal=ordinal,api=api,ret=ret,selector=selector,size=size))
creation={}
for mode,lines in logs.items():
 creates=[(i,x) for i,x in enumerate(lines) if x.startswith("T907_CREATE")]
 assert [(x.split(" key=")[1]) for _,x in creates[:5]]==[(x.split(" key=")[1]) for _,x in [(i,l) for i,l in enumerate(logs["record"]) if l.startswith("T907_CREATE")][:5]]
 first=next(i for i,x in enumerate(lines) if x.startswith("T907_TIME key="+key+" "))
 created=next(i for i,x in creates if "key="+key+" " in x)
 start=next(i for i in range(created+1,len(lines)) if lines[i].startswith("LIFT_NATIVE_START slot=1 "))
 assert created<start<first
 creation[mode]=dict(publication_line=created+1,native_start_line=start+1,first_time_line=first+1,
  slot1_history=[x for _,x in creates if x.endswith(" slot=1")],
  frequency_before_reject=[x for x in lines[:425] if "T907_TIME" in x and "sceKernelGetTscFrequency" in x])
data=Path(build["image"]).read_bytes();calls={}
for api,target in [("sceKernelReadTsc",0x1cf6a10),("sceKernelGetTscFrequency",0x1cf4cb0)]:
 rows=[];i=0
 while True:
  i=data.find(bytes([0xe8]),i)
  if i<0 or i+5>len(data):break
  if i+5+struct.unpack_from("<i",data,i+1)[0]==target:rows.append(i)
  i+=1
 calls[api]=rows
# All these are static candidates, never promoted to dynamic caller observations.
nm=subprocess.check_output(["aarch64-linux-gnu-nm","-n",build["binary"]],text=True)
functions=sorted((int(m[1],16),int(m[2],16)) for m in re.finditer(r"^([0-9a-f]+) T _fn_0x([0-9a-f]+)$",nm,re.M))
guest_functions=sorted((g,h) for h,g in functions);starts=[g for g,h in guest_functions]
callers={}
for api,sites in calls.items():
 callers[api]=[dict(guest_call=hex(site),guest_return=hex(site+5),container=hex(guest_functions[bisect.bisect_right(starts,site)-1][0]),host_container=hex(guest_functions[bisect.bisect_right(starts,site)-1][1])) for site in sites]
windows={}
for lo,hi in [(0x2de40,0x2dfa2),(0x2dfb0,0x2e149),(0x2f7c1,0x2f923),(0x30c00,0x30db0)]:
 windows[hex(lo)]=subprocess.check_output(["objdump","-D","-b","binary","-m","i386:x86-64",f"--start-address={lo}",f"--stop-address={hi}",build["image"]],text=True)
# Verify native call instructions for the candidates in the exact measured ELF.
elf_windows={}
for g,h in guest_functions:
 if g in {int(c["container"],16) for c in callers["sceKernelGetTscFrequency"]}:
  idx=functions.index((h,g));end=functions[idx+1][0] if idx+1<len(functions) else h+4096
  dis=subprocess.check_output(["aarch64-linux-gnu-objdump","-d",f"--start-address={h}",f"--stop-address={end}",build["binary"]],text=True)
  elf_windows[hex(g)]=[x for x in dis.splitlines() if re.search(r"\bbl\s",x) and "1cf4cb0" in x]
report=dict(status="OFFLINE_FIRST_DIVERGENCE_CONFIRMED",equivalence_valid=False,
 binary=dict(path=build["binary"],sha256=build["binary_sha256"]),image=dict(path=build["image"],sha256=build["image_sha256"]),
 matching_prefix=prefix,record_stream_first4=stream,
 first_reject=[x for x in logs["replay"] if x.startswith(("T907_EXPECTED","T907_REJECT"))],identity=creation,
 static_callers=callers,exact_elf_frequency_calls=elf_windows,guest_disassembly=windows,
 findings=[
 "Logical identity published before native launch and first observed time call in both runs; slot reuse maps main.2-2d3e0 to main.4-2d4b0.",
 "Native create only allocates; libc invokes launch after wrapper returns. Launch publishes readiness under thread_lock before binding/executing guest.",
 "First three API names and scalar returns match, persisted 128-byte records agree with log; no bytes written by these calls.",
 "Record main.3 calls GetTscFrequency at ordinal4 before main.4 first call; replay main.3 has not completed ordinal3 when main.4 rejects.",
 "Static frequency paths include shared lazy-init guards 0x264bc60/0x264bd98 and cached values 0x264bc58/0x264bd90; winner can depend on scheduling.",
 "No dynamic guest caller or guard result is in time records. Static candidate sites do not establish which path supplied ordinal4.",
 "Direct guest time reads and native shared-state ordering remain uncontrolled. Identical time-return prefixes cannot exclude their influence.",
 "No Bink movie observed before rejection; later record opens GLO_Relay_LOAD.bik. No causal Bink attribution."],
 minimum_missing_datum="One bounded per-thread callsite/guard tuple at first divergent initialization: guest return PC (from guest stack), guard address and acquire result for main.3/main.4. Do not rerun full capture; retain strict API/ordinal rejection.",
 t909="External E1 inventory pending; join its exact72 direct-read sites to static_callers and minimum_missing_datum, never infer dynamic execution from static inventory.")
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(report,indent=2)+"\n")
print(json.dumps(dict(status=report["status"],matching_prefix=3,identity_published_before_launch=True,frequency_static_sites=len(callers["sceKernelGetTscFrequency"]),receipt=str(a.out))))
