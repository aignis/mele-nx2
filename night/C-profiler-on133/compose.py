from pathlib import Path
import json,hashlib,shutil,struct,subprocess,datetime,os
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/C-profiler-on133';P=R/'out/133-savedata-names-prepared';I=R/'out/night-20261201/I01-dispatch-control';E=R/'out/t1923-profiler133';T=Path('/tmp/me1-build/t1925-C');B=Path('/mnt/v/masseffect/build/t1925-C');target='C-profiler-on133-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
recipe=read(E/'compose-recipe.json');receipt=read(P/'receipt.json');old=read(I/'preflight.json');frozen=read(I/'frozen-inputs.json');assert len(frozen)==546
assert recipe['bank']['status']=='PASS_AARCH64_QEMU'
assert recipe['config']['PF_DELAY_SECONDS']==0 and recipe['config']['PF_DURATION_SECONDS']==45
subs=[];effective=[dict(x) for x in frozen]
selected=dict(recipe['runtime_replace'])
for key in ['profiler_archive','renderer_archive']:
 obj=recipe[key];selected[Path(obj['path']).name]=obj
for name,obj in selected.items():
 before=next(x for x in effective if Path(x['path']).name==name)
 after=item(R/obj['path']);assert after['sha256']==obj['sha256']
 subs.append(dict(name=name,before=dict(before),after=after,reason='T1923 explicit runtime/archive replacement'));before.update(after)
assert len(subs)==8
for x in frozen[466:532]:
 name=Path(x['path']).name
 assert x['sha256']==receipt['runtime'][name]
 if name not in selected:assert recipe['preserve_runtime'][name]==x['sha256']
assert set(recipe['runtime_replace'])|set(recipe['preserve_runtime'])==set(receipt['runtime'])
assert not set(recipe['runtime_replace'])&set(recipe['preserve_runtime'])
put('parent-effective-inputs.json',frozen);put('frozen-inputs.json',effective);put('selected-object.json',subs)
art={}
for k,v in old['parent_artifacts'].items():art[k]=v
for key in ['tool_identities']:
 for x in old[key]:assert sha(x['path'])==x['sha256']
for n in ['crt-inputs.json','expected-loads.json']:shutil.copy2(I/n,O/n)
for x in read(O/'crt-inputs.json'):assert sha(x['path'])==x['sha256']
shutil.copy2(old['parent_nacp']['path'],O/(target+'.nacp'))
l=read(I/'link-command.json');l['cwd']=str(T);l['execute']=True
for j,a in enumerate(l['command']):
 if a.endswith('.a') and Path(a).name in selected:l['command'][j]=str(R/selected[Path(a).name]['path'])
 if a.startswith('-Wl,-Map,'):l['command'][j]='-Wl,-Map,'+str(B/(target+'.map'))
 elif j and l['command'][j-1]=='-o':l['command'][j]=str(B/(target+'.elf'))
put('link-command.json',l)
expected=read(R/'out/night-20261201/T1919-C-preparation/baseline-loads.json');delta={}
for sub in subs:
 if sub['name'].endswith('.a'):
  oldline='LOAD '+sub['before']['path'];delta[oldline]='LOAD '+sub['after']['path'];assert expected.count(oldline)==1
expected=[delta.get(x,x) for x in expected];put('expected-loads.json',expected);put('load-delta.json',delta)

repo='/home/icasula/e1-spin-fastpath/src'
def git(*a):return subprocess.check_output(['git','-C',repo,*a],text=True).strip()
identity=dict(repository=repo,ref='integration/me1',local_commit=git('rev-parse','integration/me1'),remote=git('ls-remote','origin','refs/heads/integration/me1'),checkout_commit=git('rev-parse','HEAD'),tree_status=git('status','--porcelain'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),explanation='Frozen link only under integration/me1 reference, no checkout source compilation and no ref mutation',disk_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
assert not identity['tree_status'];assert all(identity['disk_free'][p]>40*1024**3 for p in ['/mnt/c','/mnt/v']);put('repository-identity.json',identity)
pre=dict(task='T1925',parent='133',parent_artifacts=art,recipe=item(E/'compose-recipe.json'),reused_preflight=item(R/'out/night-20261201/T1895-hle-indexed133-preflight/preflight.json'),authorization='T1925 accepts T1923 recipe, remote1e1bd513 and QEMU bank; no banks repeated',substitution=subs,unchanged_inputs=538,counts=dict(corpus=466,runtime=66,archives=14),corpus_response=old['corpus_response'],tool_identities=old['tool_identities'],integration_reference=identity,parent_nacp=item(O/(target+'.nacp')),staging=dict(cwd=str(T),outputs=str(B)),banks_repeated=False,ftp=False)
put('preflight.json',pre)
assert not T.exists();T.mkdir(parents=True);B.mkdir(parents=True,exist_ok=True)
for x in frozen[466:532]:
 n=Path(x['path']).name;s=next((s['after'] for s in subs if s['name']==n),x);shutil.copy2(s['path'],T/n);assert sha(T/n)==s['sha256']
os.environ['DEVKITPRO']='/opt/devkitpro'
with (O/'link.log').open('w') as f:subprocess.run(l['command'],cwd=T,stdout=f,stderr=subprocess.STDOUT,check=True)
loads=[s.strip() for s in (B/(target+'.map')).read_text().splitlines() if s.startswith('LOAD ')];assert loads==read(O/'expected-loads.json') and len(loads)==554;put('load-order-comparison.json',dict(status='PASS',count=554,ordered_exact=True))
with (O/'libgcc-patch.log').open('w') as f:subprocess.run(['python3',str(I/'tools/patch_replay_libgcc.py'),str(B/(target+'.elf')),str(B/(target+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(B/(target+'-nx2.elf')),str(B/(target+'.nro')),'--nacp='+str(O/(target+'.nacp'))],check=True)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(I/'tools/check_nro.py'),str(B/(target+'.nro')),str(B/(target+'-nx2.elf'))],stdout=f,stderr=subprocess.STDOUT,check=True)
subprocess.run(['python3',str(R/'out/night-20261201/T1920-C-heap-gate/check_final.py'),'--elf',str(B/(target+'-nx2.elf')),'--map',str(B/(target+'.map')),'--delta',str(O/'load-delta.json'),'--output',str(O/'heap-load-wrapper-gate.json')],check=True)
art={}
for k,s in [('nro','.nro'),('elf_raw','.elf'),('elf_final','-nx2.elf'),('map','.map')]:
 p=B/(target+s);dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
art['nacp']=item(O/(target+'.nacp'));art['nacp']['path']=str((O/(target+'.nacp')).relative_to(R));put('artifacts.json',art)
for x in effective:assert sha(x['path'])==x['sha256']
put('post-link-input-check.json',dict(status='PASS',effective_inputs=546,unchanged=538,changed=8,corpus_unchanged=466,barriers_preserved=True))
print('LINK_CHECK_NRO_PASS',art['nro'],flush=True)
