from pathlib import Path
import json,hashlib,shutil,struct,subprocess,datetime,os
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/H01-hle-indexed';P=R/'out/133-savedata-names-prepared';I=R/'out/night-20261201/I01-dispatch-control';E=R/'out/night-20261201/hle-indexed-133';T=Path('/tmp/me1-build/t1900-H01');B=Path('/mnt/v/masseffect/build/t1900-H01');target='H01-hle-indexed-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n')
recipe=read(E/'compose-recipe.json');receipt=read(P/'receipt.json');old=read(I/'preflight.json');frozen=read(I/'frozen-inputs.json');assert len(frozen)==546
for x in frozen:
 if Path(x['path']).name in receipt['runtime']:assert x['sha256']==receipt['runtime'][Path(x['path']).name]
 elif x['path'] in receipt['corpus']:assert x['sha256']==receipt['corpus'][x['path']]
 else:assert x['sha256']==receipt['effective_archives'][x['path']]
 assert sha(x['path'])==x['sha256'],x['path']
subs=[];effective=[dict(x) for x in frozen]
for obj in recipe['objects']:
 name=obj['object'];before=next(x for x in effective if Path(x['path']).name==name);assert before['sha256']==obj['baseline_sha256'];after=item(E/('ON-'+name));assert after['sha256']==obj['candidate_sha256'];rc=read(E/obj['compile_receipt']);assert rc['object']['sha256']==after['sha256'] and rc['compile_returncode']==0
 subs.append(dict(name=name,before=dict(before),after=after,receipt=item(E/obj['compile_receipt'])));before.update(after)
assert {s['after']['sha256'] for s in subs}=={'f2041a62a4c5326f6430799243a68dced6d0a5a99a5625dee3aac96282ca3cc6','bd075d7fe6e430a4e71c9b7fa87ef8f411b7003fd20002f904620135631b912d'}
put('parent-effective-inputs.json',frozen);put('frozen-inputs.json',effective);put('selected-object.json',subs)
art={}
for k,v in old['parent_artifacts'].items():assert sha(v['path'])==v['sha256'];art[k]=v
for key in ['tool_identities']:
 for x in old[key]:assert sha(x['path'])==x['sha256']
for n in ['crt-inputs.json','expected-loads.json']:shutil.copy2(I/n,O/n)
for x in read(O/'crt-inputs.json'):assert sha(x['path'])==x['sha256']
shutil.copy2(old['parent_nacp']['path'],O/(target+'.nacp'))
l=read(I/'link-command.json');l['cwd']=str(T);l['execute']=True
for j,a in enumerate(l['command']):
 if a.startswith('-Wl,-Map,'):l['command'][j]='-Wl,-Map,'+str(B/(target+'.map'))
 elif j and l['command'][j-1]=='-o':l['command'][j]=str(B/(target+'.elf'))
put('link-command.json',l)
repo='/home/icasula/e1-spin-fastpath/src'
def git(*a):return subprocess.check_output(['git','-C',repo,*a],text=True).strip()
identity=dict(repository=repo,ref='integration/me1',local_commit=git('rev-parse','integration/me1'),remote=git('ls-remote','origin','refs/heads/integration/me1'),checkout_commit=git('rev-parse','HEAD'),tree_status=git('status','--porcelain'),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),explanation='Frozen link only under integration/me1 reference, no checkout source compilation and no ref mutation',disk_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
assert not identity['tree_status'];assert all(identity['disk_free'][p]>40*1024**3 for p in ['/mnt/c','/mnt/v']);put('repository-identity.json',identity)
pre=dict(task='T1900',parent='133',parent_artifacts=art,recipe=item(E/'compose-recipe.json'),reused_preflight=item(R/'out/night-20261201/T1895-hle-indexed133-preflight/preflight.json'),authorization='Orchestrator T1900 accepts f2041a62/bd075d7f, corrected38-argument banks and real savedata;66 hashes and remote fe2380da verified; future_composition N02 obsolete',substitution=subs,unchanged_inputs=544,counts=dict(corpus=466,runtime=66,archives=14),corpus_response=old['corpus_response'],tool_identities=old['tool_identities'],integration_reference=identity,parent_nacp=item(O/(target+'.nacp')),staging=dict(cwd=str(T),outputs=str(B)),banks_repeated=False,ftp=False)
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
art={}
for k,s in [('nro','.nro'),('elf_raw','.elf'),('elf_final','-nx2.elf'),('map','.map')]:
 p=B/(target+s);dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
art['nacp']=item(O/(target+'.nacp'));art['nacp']['path']=str((O/(target+'.nacp')).relative_to(R));put('artifacts.json',art)
for x in effective:assert sha(x['path'])==x['sha256']
put('post-link-input-check.json',dict(status='PASS',effective_inputs=546,unchanged=544,changed=2,corpus_unchanged=466,barriers_preserved=True))
print('LINK_CHECK_NRO_PASS',art['nro'],flush=True)
