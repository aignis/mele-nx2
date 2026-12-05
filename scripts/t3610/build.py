"""T3610: rebuild the selected control frame with its existing shared clock endpoint."""
import json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3610';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3610');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3610-control-frame-clock'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
rec=json.loads((R/'out/t3228/t3187_frame.o.receipt.json').read_text());pins={x['git_path']:x['commit'] for x in rec['sources']+rec['headers'] if x.get('origin')=='git'};gp=rec['sources'][0]['git_path'];pins[gp]=c
for n in ['t3318_clock.h','lift_capture_context.h','lift_session.h','lift_2c0.h']:pins['runtime/switch/source/'+n]=c
for p,k in pins.items():
 t=S/p;t.parent.mkdir(parents=True,exist_ok=True);t.write_bytes(subprocess.check_output(G+['show',k+':'+p]))
w=B/'compile_with_receipt.py';w.write_bytes(subprocess.check_output(G+['show',c+':scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));import compile_with_receipt as wrapper
orig=wrapper._record_git_file_before
wrapper._record_git_file_before=lambda repo,commit,path,local:orig(repo,pins[path],path,local)
oldroot=rec['sources'][0]['local_path'][:-len(gp)].rstrip('/');cmd=[x.replace(oldroot,str(S)) for x in rec['command']];obj=B/'t3187_frame.o';dep=B/'frame.d'
for flag,val in [('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=val
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe');subprocess.run(probe,check=True,capture_output=True)
headers=[]
for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
 q=Path(p)
 if q.is_relative_to(S) and q!=S/gp:headers.append((q.relative_to(S).as_posix(),str(q)))
r,rc,out,err=wrapper.compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(O/'frame.receipt.json'),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/'build.log').write_text(out+err);assert rc==0,err;assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in r['sources']+r['headers']);shutil.copyfile(obj,O/obj.name)
(O/'build.json').write_text(json.dumps(dict(commit=c,object=str(O/obj.name),sha256=sha(O/obj.name),pins=pins,receipt=str(O/'frame.receipt.json'),replaces='/mnt/v/masseffect/me1-sw2/out/t3228/t3187_frame.o',old_sha256='809be764097254c0ec46e8913ea3852318f55562f0a81d18d2ea3f5f3f3c381d'),indent=2)+'\n');print('PASS',sha(O/obj.name))
