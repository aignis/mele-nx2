"""Clean F2 link from the F1 command, replacing only the renderer and accredited bridge."""
from pathlib import Path
import json,subprocess,hashlib,shlex,os,shutil,sys
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2191-f2a';B=Path('/tmp/me1-build/t2191-link');F=R.parent/'build/t2191-f2a';T='F2a-21-22-ME1'
for p in [O,B,F]:p.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
m=read(R/'out/t2033-f1/link-command.json');ref=read(R/'out/t2033-f1/verification.json');bridge=next(x for x in read(O/'objects.json')['objects'] if x['member']=='lift_videocore_bridge.o')
assert sha(bridge['path'])==bridge['sha256'];br=read(bridge['receipt']);assert br['object']['sha256']==bridge['sha256'] and br['compile_returncode']==0
G=['git','--git-dir='+str(R/'.git')];head=read(O/'source-selection.json')['source_commit']
for y in br['sources']+br['headers']:
 assert hashlib.sha256(subprocess.check_output(G+['show',head+':'+y['git_path']])).hexdigest()==y['sha256_after']==y['git_blob_sha256']
cmd=[];replaced=[]
for token in m['command']:
 selected=None
 if token.endswith('/libvideocore.a'):selected=str(O/'libvideocore-f2a.a')
 elif Path(token).name=='lift_videocore_bridge.o':selected=bridge['path']
 if selected:cmd.append(selected);replaced.append(dict(previous=token,selected=selected))
 else:cmd.append(token)
assert len(replaced)==2
raw=F/(T+'.elf');cmd[cmd.index('-o')+1]=str(raw);cmd=[('-Wl,-Map,'+str(F/(T+'.map'))) if x.startswith('-Wl,-Map,') else x for x in cmd]
inputs=[x for x in cmd if x.endswith(('.o','.a'))];rsp=[]
for token in cmd:
 if token.startswith('@'):
  rsp.append(token[1:]);inputs+=shlex.split(Path(token[1:]).read_text())
configuration=dict(feature_5572='ABSENT_F2A',scope='Only 2.1/2.2 over physical F1; no cfg asset required')
dump('configuration.json',configuration)
f1=R/'out/t2033-f1/F1-runtime-ME1.nro';assert sha(f1)==ref['artifacts'][f1.name]['sha256']
dump('link-command.json',dict(command=cmd,cwd=str(B),env=m['env'],source_commit=head,reference_F1=ref['artifacts']))
if '--prepare' in sys.argv:
 dump('preflight.json',dict(status='PREPARED_AWAIT_FINAL_LIBRARY',replacements=replaced,inputs={p:sha(p) for p in inputs if p!=str(O/'libvideocore-f2a.a')},response_files={p:sha(p) for p in rsp},configuration=configuration));print('PREPARED_F1_LINK_AND_OFF_ASSET');sys.exit(0)
assert not raw.exists(),'Refuse overwrite of final artifact'
package=read(O/'receipt.json');assert sha(O/'libvideocore-f2a.a')==package['archive']['sha256']
before={p:sha(p) for p in inputs}
expected_F1=read(R/'out/t2033-f1/link-index.json')['inputs']
changed_inputs={str(O/'libvideocore-f2a.a'),bridge['path']}
for ip,h in before.items():
 if ip not in changed_inputs:assert expected_F1[ip]==h,('Inherited F1 input changed',ip)
for rp,h in read(R/'out/t2181-f2/link-index.json')['response_files'].items():assert sha(rp)==h,('Inherited corpus response changed',rp)
assert read(W/'metadata/t2033/link-command.json')==m,'F1 link command differs from published receipt'
dump('link-index.json',dict(source_commit=head,reference_F1=ref['artifacts'],replacements=replaced,inputs=before,response_files={p:sha(p) for p in rsp},known_provenance_gap='Inherited corpus generator and historical object provenance limitations remain'))
os.environ.update(m['env']);run(cmd,'run-link.log');assert all(sha(p)==h for p,h in before.items())
elf=F/(T+'-nx2.elf');run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log');nro=F/(T+'.nro');run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log');run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
run(['python3',str(R/'out/t1967/tools/verify_elf.py'),str(elf),'--json',str(O/'global-call-gate.json')],'global-call-gate.log')
q=read(R/'out/t2033-f1/qemu.json');results=[]
for i,row in enumerate(q['results']):
 qc=row['command'][:];target=O/('qemu-'+str(i)+'.bin');qc[-1]=str(target);run(qc,'qemu-'+str(i)+'.log');h=sha(target);assert h==row['sha256'];results.append(dict(command=qc,sha256=h,rc=0))
dump('qemu.json',dict(status='PASS',cases=64,results=results,scope='Directed inherited table-dispatch bank; not Horizon or GPU validation'))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:
 shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
dump('verification.json',dict(task='T2191',source_commit=head,link='PASS',check_nro='PASS',global_gate=read(O/'global-call-gate.json'),qemu='PASS',artifacts=artifacts,configuration=configuration,FTP=False,review='PENDING',ISA='PENDING',candidate_only=True,scope='F2a only 2.1/2.2 over physical F1; no 2.3; graphics/performance pending Switch2',known_provenance_gap='Inherited objects retained by hash; no global source-to-object PASS'))
print('F2_LINK_CHECK_QEMU_PASS',artifacts[T+'.nro'])
