"""Compile combined published overlay, retaining TIMER and E3 revision/context."""
import json,subprocess,sys,hashlib,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3218';B=Path('/tmp/me1-build/t3218');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
plan=json.loads((O/'overlay-plan.json').read_text());c=plan['commit'];assert (O/'remote.txt').read_text().split()[0]==c
for gp in plan['files']:
 p=S/gp;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(G+['show',c+':'+gp]))
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
rec=plan['receipt_template'];srcrow=rec['sources'][0];oldroot=srcrow['local_path'][:-len(srcrow['git_path'])].rstrip('/');cmd=[x.replace(oldroot,str(S)) for x in rec['command']];obj=B/'lift_overlay.o';dep=B/'overlay.d'
for i,arg in enumerate(cmd):
 if arg=='-o':cmd[i+1]=str(obj)
 if arg=='-MF':cmd[i+1]=str(dep)
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:];deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if Path(p).is_file()};src=cmd[cmd.index('-c')+1];headers=[(Path(p).relative_to(S).as_posix(),p) for p in before if Path(p).is_relative_to(S) and p!=src]
rp=O/'lift_overlay.o.receipt.json';r,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(srcrow['git_path'],src)],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/'overlay.log').write_text(stdout+stderr);assert rc==0,stderr[-2000:];assert all(sha(p)==h for p,h in before.items());assert all(h['sha256_before']==h['sha256_after']==h['git_blob_sha256'] for h in r['sources']+r['headers'])
output=O/obj.name;shutil.copy2(obj,output);nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(output)],text=True)
for symbol in ('lift_capture_exit_revision','lift_capture_mark_prepare','lift_capture_mark_commit','lift_capture_io_close_untracked'):assert any(l.endswith(' '+symbol) for l in nm.splitlines()),symbol
assert 'lift_frame_wait_begin' in nm and 'lift_frame_wait_end' in nm
(O/'overlay-handoff.json').write_text(json.dumps(dict(task='T3218',source_commit=c,objects=[dict(member=obj.name,path=str(output),sha256=sha(output),receipt=str(rp),receipt_sha256=sha(rp))],TIMER=True,HUD_revision=True,exit_closure=True,final_E3_objects_pending=False),indent=2)+'\n');print('PASS overlay TIMER + HUD + close',sha(output))

