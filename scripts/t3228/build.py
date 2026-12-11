"""Compile combined IO and refreshed joint writer with generated receipts."""
import json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3228';B=Path('/tmp/me1-build/t3228');S=B/'source';G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ('/mnt/c','/mnt/v','/tmp'):assert shutil.disk_usage(p).free>40*1024**3
plan=json.loads((O/'plan.json').read_text());c=plan['commit'];assert (O/'remote.txt').read_text().split()[0]==c
S.mkdir(parents=True,exist_ok=True)
for gp in {r['git_path'] for u in plan['units'] for r in u['mapping']}:
 target=S/gp;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(subprocess.check_output(G+['show',c+':'+gp]))
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
results=[]
for u in plan['units']:
 name=u['member'];rec=u['receipt'];source=rec['sources'][0];oldroot=source['local_path'][:-len(source['git_path'])].rstrip('/');cmd=[a.replace(oldroot,str(S)) for a in rec['command']];obj=B/'objects'/name;obj.parent.mkdir(exist_ok=True);dep=obj.with_suffix('.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 for i,arg in enumerate(cmd):
  if arg=='-MF':cmd[i+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if Path(p).is_file()};src=cmd[cmd.index('-c')+1];gp=Path(src).relative_to(S).as_posix();headers=[(Path(p).relative_to(S).as_posix(),p) for p in before if Path(p).is_relative_to(S) and p!=src]
 rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,src)],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-2000:];assert all(sha(p)==h for p,h in before.items());assert all(r['git_blob_sha256']==r['sha256_before']==r['sha256_after'] for r in receipt['sources']+receipt['headers'])
 target=O/name;shutil.copy2(obj,target);depout=O/(name+'.dependencies.json');depout.write_text(json.dumps(before,indent=2)+'\n');nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(target)],text=True)
 if name=='lift_nro_io.o':
  for symbol in ('lift_frame_aux_start','lift_frame_aux_end','lift_capture_fd_close','lift_session_detach_log','lift_log_close'):assert any(l.endswith(' '+symbol) for l in nm.splitlines()),symbol
 elif name=='t3161_joint.o':
  for symbol in ('lift_frame_begin','lift_frame_cut','lift_frame_end','lift_capture_write_identity','lift_capture_io_open','lift_capture_io_close'):assert any(l.endswith(' '+symbol) for l in nm.splitlines()),symbol
  assert next(h['git_blob_sha256'] for h in receipt['headers'] if h['git_path']=='runtime/switch/source/lift_frame_accounting.h')==plan['writer_frame_header_new']
 results.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),dependencies=str(depout),dependencies_sha256=sha(depout),source_commit=c,source_sha256=sha(src)));print('PASS',name,sha(target),flush=True)
(O/'handoff.json').write_text(json.dumps(dict(task='T3228',status='PASS_COMBINED_IO_AND_RECOMPILED_WRITER',source_commit=c,objects=results,writer_calls_verified=['lift_frame_begin','lift_frame_cut','lift_frame_end','lift_capture_write_identity','lift_capture_io_open','lift_capture_io_close'],writer_dependency_changed=True,frame_header_old=plan['writer_frame_header_old'],frame_header_new=plan['writer_frame_header_new'],overlay_untouched=True,link_pending=True),indent=2)+'\n')






