from pathlib import Path
import json,subprocess,hashlib,shlex,os,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';tag='t2033-f1';assert tag.replace('-','').isalnum();O=R/'out'/tag;B=Path('/tmp/me1-build')/tag;F=R.parent/'build'/tag;T='F1-runtime-ME1'
for p in [O,B,F]:p.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
m=read(R/'out/t1992-f1a/link-command.json');selected=read(W/'metadata/t2019/compose-recipe.json')['selected']
for x in read(O/'objects/fea1d058/objects.json')['objects']:
 selected[x['object']]=dict(path=str(O/'objects/fea1d058'/x['object']),sha256=x['sha256'],receipt=x['receipt'],task='T2033')
cmd=[];replaced=[]
for token in m['command']:
 name=Path(token).name
 if name in selected:
  x=selected[name];p=x['path'].replace(chr(92),'/').replace('V:/','/mnt/v/');assert sha(p)==x['sha256'];cmd.append(p);replaced.append(dict(previous=token,selected=p,sha256=x['sha256'],reason=x['task']))
 else:cmd.append(token)
assert len(replaced)==10
raw=F/(T+'.elf');assert not raw.exists();cmd[cmd.index('-o')+1]=str(raw);cmd=[('-Wl,-Map,'+str(F/(T+'.map'))) if x.startswith('-Wl,-Map,') else x for x in cmd]
inputs=[x for x in cmd if x.endswith(('.o','.a'))];inputs += shlex.split((R/'out/t1992-f1a/corpus.rsp').read_text());before={p:sha(p) for p in inputs};dump('link-index.json',dict(base='fea1d05837fb69e1f1e253ba177c9105d9c35e0b',replacements=replaced,inputs=before,known_provenance_gap='Inherited corpus source-to-object generator version remains unaccredited'))
os.environ.update(m['env']);dump('link-command.json',dict(command=cmd,cwd=str(B),env=m['env']));run(cmd,'run-link.log');assert all(sha(p)==h for p,h in before.items())
elf=F/(T+'-nx2.elf');run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log');nro=F/(T+'.nro');run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log');run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
run(['python3',str(R/'out/t1967/tools/verify_elf.py'),str(elf),'--json',str(O/'global-call-gate.json')],'global-call-gate.log')
q=read(R/'out/t1980-f0/qemu.json');results=[]
for i,row in enumerate(q['results']):
 qc=row['command'][:];target=O/('qemu-'+str(i)+'.bin');qc[-1]=str(target);run(qc,'qemu-'+str(i)+'.log');h=sha(target);assert h==row['sha256'];results.append(dict(command=qc,sha256=h,rc=0))
dump('qemu.json',dict(status='PASS',cases=64,results=results,scope='Directed inherited table-dispatch bank; quota and callback ABI banks passed in task deliveries; no Horizon/physical equivalence'))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
dump('verification.json',dict(task='T2033',link='PASS',check_nro='PASS',global_gate=read(O/'global-call-gate.json'),qemu='PASS',artifacts=artifacts,FTP=False,review='PENDING',ISA='PENDING',Auditor='PENDING valida la fase contra el plan',scope='F1 complete1.1-1.5; Thor2 pending before FTP',known_provenance_gap='Inherited objects retained by hash; no global source-to-object PASS'))
print('F1_LINK_CHECK_QEMU_PASS',artifacts[T+'.nro'])
