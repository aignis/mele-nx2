from pathlib import Path
import subprocess,json,hashlib,shutil
W=Path("/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869")
R=W/"scripts/t1695"; S=Path("/mnt/v/masseffect/me1-sw2/out/cached-upload-on133/source")
O=Path("/mnt/v/masseffect/me1-sw2/out/cached-upload-on133")
T=Path("/tmp/me1-build/t1695"); T.mkdir(parents=True,exist_ok=True)
receipt=json.loads(Path("/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/receipt.json").read_text())
base=receipt["objects"][0]["command"]
plans=[]
for f in ["vk_rasterizer.cpp","backend.cpp"]:
 member={"buffer.cpp":"src__video_core__buffer_cache__buffer.cpp.o","buffer_cache.cpp":"src__video_core__buffer_cache__buffer_cache.cpp.o","vk_rasterizer.cpp":"src__video_core__renderer_vulkan__vk_rasterizer.cpp.o","backend.cpp":"backend.cpp.o"}[f]
 cmd=list(base)
 if f in ["backend.cpp","vk_rasterizer.cpp"]:
  inherited=json.loads(Path("/home/icasula/e2-t1404-merged/merged-receipt.json").read_text())
  cmd=list(next(x for x in inherited["objects"] if x["member"]==member)["command"])
 cmd.insert(1,"-I"+str(S));cmd[cmd.index("-c")+1]=str(S/f)
 cmd[cmd.index("-o")+1]=str(T/member);cmd[cmd.index("-MF")+1]=str(T/(member+".d"))
 # dependency-only pass, not an object compilation
 depcmd=cmd.copy();depcmd.remove("-c");depcmd += ["-M"]
 q=subprocess.run(depcmd,capture_output=True,text=True)
 if q.returncode: print(q.stderr[-4000:]);raise SystemExit(q.returncode)
 import sys;sys.path.insert(0,str(R));sys.path.insert(0,str(W/"scripts/t1690"));import compile_with_receipt as wrapper
 deps=wrapper.parse_depfile(cmd[cmd.index("-MF")+1]);headers=[]
 for name in sorted(set(deps)):
  p=Path(name)
  if p==S/f or not p.is_file():continue
  # all discovered inputs, including toolchain headers, bound to Git blobs
  b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
  gp="scripts/t1695/dependencies/"+h+"/"+p.name
  target=W/gp;target.parent.mkdir(parents=True,exist_ok=True)
  if not target.exists():target.write_bytes(b)
  headers.append([gp,str(p)])
 plans.append(dict(source=f,member=member,command=cmd,headers=headers))
previous=json.loads((O/"build-plan.json").read_text())
plans=[p for p in previous if p["source"] not in ["vk_rasterizer.cpp","backend.cpp"]]+plans
(O/"build-plan.json").write_text(json.dumps(plans,indent=2));print("Dependency plans",[(p["source"],len(p["headers"])) for p in plans])
