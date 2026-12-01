from pathlib import Path
import json,shutil,hashlib,subprocess,sys
W=Path('/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869');O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133');D=O/'t1703';D.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t1690'));import compile_with_receipt as wrapper
r=json.loads((O/'backend.cpp.o.receipt.json').read_text());recipe=json.loads((O/'compose-recipe.json').read_text())
shutil.copy2(O/'compose-recipe.json',D/'compose-recipe.before.json')
for n in ['backend.cpp.o','backend.cpp.o.receipt.json','backend.cpp.o.log']:
 shutil.copy2(O/n,D/('historical-'+n))
recipe['ready']=False;(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
S=D/'source';shutil.copytree(O/'source',S,dirs_exist_ok=True)
cmd=[s.replace(str(O/'source'),str(S)) for s in r['command']]
T=Path('/tmp/me1-build/t1703');T.mkdir(parents=True,exist_ok=True)
cmd[cmd.index('-o')+1]=str(T/'backend.cpp.o');cmd[cmd.index('-MF')+1]=str(T/'backend.cpp.o.d')
dep=list(cmd);dep.remove('-c');dep.append('-M');p=subprocess.run(dep,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
headers=[];src=str(S/'backend.cpp')
for name in sorted(set(wrapper.parse_depfile(str(T/'backend.cpp.o.d')))):
 path=Path(name)
 if str(path)==src or not path.is_file():continue
 b=path.read_bytes();h=hashlib.sha256(b).hexdigest();gp='scripts/t1703/dependencies/'+h+'/'+path.name
 target=W/gp;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
 headers.append([gp,str(path)])
gp='scripts/t1703/source/backend.cpp';target=W/gp;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
plan=dict(command=cmd,source=[gp,src],headers=headers)
(D/'build-plan.json').write_text(json.dumps(plan,indent=2));print('prepared',len(headers),'headers')
