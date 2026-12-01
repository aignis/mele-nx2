from pathlib import Path
import json,subprocess,hashlib,sys
W=Path("/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869");R=W/"scripts/t1698";O=Path("/mnt/v/masseffect/me1-sw2/out/cached-upload-on133");T=Path("/tmp/me1-build/t1698");T.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(W/"scripts/t1690"));import compile_with_receipt as wrapper
original=json.loads((O/"build-plan.json").read_text());plans=[]
for row in original:
 if row["source"]=="backend.cpp":continue
 cmd=row["command"];member=row["member"]
 cmd[cmd.index("-o")+1]=str(T/member);cmd[cmd.index("-MF")+1]=str(T/(member+".d"))
 depcmd=list(cmd);depcmd.remove("-c");depcmd.append("-M")
 p=subprocess.run(depcmd,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 headers=[]
 for name in sorted(set(wrapper.parse_depfile(cmd[cmd.index("-MF")+1]))):
  path=Path(name)
  if path==O/"source"/row["source"] or not path.is_file():continue
  b=path.read_bytes();h=hashlib.sha256(b).hexdigest();gp="scripts/t1698/dependencies/"+h+"/"+path.name
  target=W/gp;target.parent.mkdir(parents=True,exist_ok=True)
  if not target.exists():target.write_bytes(b)
  headers.append([gp,str(path)])
 plans.append(dict(source=row["source"],member=member,command=cmd,headers=headers))
(O/"build-plan.json").write_text(json.dumps(plans,indent=2));print([(p["source"],len(p["headers"])) for p in plans])
