from pathlib import Path
import json,subprocess,hashlib,shlex,os,shutil
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';tag=os.environ.get('T1992_RUN','t1992-f1a');assert tag.replace('-','').isalnum();O=R/'out'/tag;B=Path('/tmp/me1-build')/tag;F=R.parent/'build'/tag;T='F1a-quota-no-profiler-ME1'
for p in [O,B,F]:p.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(c,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
m=read(R/'out/t1980-f0/link-command.json');c=m['command'];rows=read(R/'out/t1967/receipt.json')['rows'];corpus={Path(x['object']).name:x for x in rows};assert len(corpus)==466
quota=R/'out/night-20261201/quota-native/t1977-bare_dispatch_guest.o';assert sha(quota)=='e56f426cae6bdfe0d23b2b258cdf50d13ac254fc4bf38b1f873a7069993bf504'
call=R/'out/t1967/runtime-hook/bare_guest_call.o';assert sha(call)=='fe1da0550254c7c317d883ed63594d071c18dfe4554aa0da356755192e028830'
cmd=[];replaced=[]
for token in c:
 if token.startswith('@'):
  old=shlex.split(Path(token[1:]).read_text());new=[]
  for p in old:
   x=corpus[Path(p).name];assert sha(x['object'])==x['object_sha256'];new.append(x['object']);replaced.append(dict(previous=p,selected=x['object'],sha256=x['object_sha256'],reason='T1967 no profiler corpus'))
  assert len(new)==466;(O/'corpus.rsp').write_text('\n'.join(shlex.quote(x) for x in new)+'\n');cmd.append('@'+str(O/'corpus.rsp'))
 elif Path(token).name in ['bare_dispatch_guest.o','bare_guest_call.o']:
  p=quota if Path(token).name=='bare_dispatch_guest.o' else call;cmd.append(str(p));replaced.append(dict(previous=token,selected=str(p),sha256=sha(p),reason='T1977 quota' if p==quota else 'T1967 final runtime hook'))
 else:cmd.append(token)
assert len(replaced)==468
raw=F/(T+'.elf');assert not raw.exists();cmd[cmd.index('-o')+1]=str(raw);cmd=[('-Wl,-Map,'+str(F/(T+'.map'))) if x.startswith('-Wl,-Map,') else x for x in cmd]
inputs=[x for x in cmd if x.endswith(('.o','.a'))];inputs += [x['selected'] for x in replaced if x['reason']=='T1967 no profiler corpus'];before={p:sha(p) for p in inputs};dump('link-index.json',dict(base='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4',replacements=replaced,inputs=before,known_provenance_gap='Inherited corpus source-to-object generator version remains unaccredited'))
os.environ.update(m['env']);dump('link-command.json',dict(command=cmd,cwd=str(B),env=m['env']));run(cmd,'run-link.log');assert all(sha(p)==h for p,h in before.items())
elf=F/(T+'-nx2.elf');run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(raw),str(elf)],'patch-libgcc.log');nro=F/(T+'.nro');run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log');run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(elf)],'check_nro.log')
run(['python3',str(R/'out/t1967/tools/verify_elf.py'),str(elf),'--json',str(O/'global-call-gate.json')],'global-call-gate.log')
q=read(R/'out/t1980-f0/qemu.json');results=[]
for i,row in enumerate(q['results']):
 qc=row['command'][:];target=O/('qemu-'+str(i)+'.bin');qc[-1]=str(target);run(qc,'qemu-'+str(i)+'.log');h=sha(target);assert h==row['sha256'];results.append(dict(command=qc,sha256=h,rc=0))
dump('qemu.json',dict(status='PASS',cases=64,results=results,scope='Directed inherited table-dispatch bank; quota and callback ABI banks passed in task deliveries; no Horizon/physical equivalence'))
artifacts={}
for p in [raw,elf,nro,F/(T+'.map')]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(bytes=p.stat().st_size,sha256=sha(p))
dump('verification.json',dict(task='T1992',link='PASS',check_nro='PASS',global_gate=read(O/'global-call-gate.json'),qemu='PASS',artifacts=artifacts,FTP=False,review='PENDING',ISA='PENDING',Auditor='PENDING valida la fase contra el plan',scope='Only1.1 quota and1.2 profiler removal',known_provenance_gap='Inherited objects retained by hash; no global source-to-object PASS'))
print('F1A_LINK_CHECK_QEMU_PASS',artifacts[T+'.nro'])
