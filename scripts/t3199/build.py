"""Compile only the reconciled consumer with committed combined Git inputs."""
import os,hashlib,json,subprocess,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3199';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3199');B.mkdir(parents=True,exist_ok=True);S=B/'source';S.mkdir(exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ('/mnt/c','/mnt/v','/tmp'):assert shutil.disk_usage(p).free>40*1024**3
plan=json.loads((R/'out/t3197/reconciliation.json').read_text())['pending_rebuild'];rows=plan['input_manifest'];files={r['git_path']:r for r in rows if r['origin']=='git'}
commit=sys.argv[1];branch='e2/t3199-combined-sources';remote=(O/'source-remote.txt').read_text().split()[0];assert remote==commit
# Read exact committed blobs in one batch, no mutable source checkout.
keys=list(files);data=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(commit+':'+p for p in keys)+'\n').encode());pos=0;blobs={}
for p in keys:
 end=data.index(b'\n',pos);size=int(data[pos:end].split()[2]);body=data[end+1:end+1+size];pos=end+size+2;assert hashlib.sha256(body).hexdigest()==files[p]['git_blob_sha256'];blobs[p]=body
for r in rows:
 if r['origin']=='git':
  target=Path(r['planned_local_path'].replace('/tmp/me1-build/t3197-combined/source',str(S)));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blobs[r['git_path']])
 else:assert sha(r['local_path'])==r['sha256_before'],r['local_path']
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
cmd=[a.replace('/tmp/me1-build/t3197-combined',str(B)) for a in plan['command']];obj=Path(cmd[cmd.index('-o')+1]);obj.parent.mkdir(exist_ok=True);dep=Path(cmd[cmd.index('-MF')+1]);dep.parent.mkdir(parents=True,exist_ok=True)
# Actual compiler class dump proves the instantiated layout of this object.
cmd+=['-fdump-lang-class='+str(B/'layout.class')]
src=cmd[cmd.index('-c')+1];gp=next(r['git_path'] for r in rows if r['planned_local_path'].endswith('/buffer_cache.cpp'))
headers=[(r['git_path'],r['planned_local_path'].replace('/tmp/me1-build/t3197-combined/source',str(S))) for r in rows if r['origin']=='git' and r['git_path']!=gp]
rec,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(O/'buffer_cache.receipt.json'),command=cmd,source_repo=str(R),source_commit=commit,sources=[(gp,src)],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-2000:];assert all(r['sha256_before']==r['sha256_after']==r['git_blob_sha256'] for r in rec['sources']+rec['headers'])
shutil.copy2(obj,O/obj.name);layout=(B/'layout.class').read_text();i=layout.index('Class T8::Profile::Snapshots');snapshot=layout[i:i+200];assert 'size=952' in snapshot,snapshot
account=next(r for r in rows if r.get('git_path','').endswith('/t3157_accounting.h'));host=next(r for r in rows if r.get('git_path','').endswith('/t351_host_import.h'));assert b'Driver,RangePreparation,Kinds' in blobs[account['git_path']] and b'T3157::Scope prepare(T3157::RangePreparation)' in blobs[host['git_path']]
(O/'verification.json').write_text(json.dumps(dict(task='T3199',status='COMPILED_LAYOUT952_V2_17_SCOPES',source_commit=commit,source_branch=branch,remote=remote,object=str(O/obj.name),sha256=sha(O/obj.name),receipt_sha256=sha(O/'buffer_cache.receipt.json'),snapshot_layout=snapshot,accounting_header=account,range_header=host,command=cmd),indent=2)+'\n');print('PASS',sha(O/obj.name),str(O/obj.name),flush=True)

