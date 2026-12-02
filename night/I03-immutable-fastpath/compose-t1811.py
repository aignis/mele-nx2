from pathlib import Path
import json,hashlib,subprocess,shutil,os,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I03-immutable-fastpath'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
pre=json.loads((O/'preflight.json').read_text()); frozen=json.loads((O/'frozen-inputs.json').read_text());l=json.loads((O/'link-command.json').read_text())
for x in frozen+pre['tool_identities']+[pre['recipe'],pre['frozen_inputs'],pre['link_command'],pre['corpus_response']]+pre['reusable_evidence']+[pre['crt_inputs'],pre['expected_ordered_LOAD'],pre['parent_nacp']]+list(pre['parent_artifacts'].values())+json.loads((O/'crt-inputs.json').read_text()):
 assert sha(Path(x['path']) if Path(x['path']).is_absolute() else R/x['path'])==x['sha256'],x['path']
for x in [pre['parent_verification'],pre['parent_effective_inputs'],pre['incremental_expectations'],pre['substitution'][0]['receipt'],pre['substitution'][1]['receipt']]:assert sha(x['path'])==x['sha256']
parent_inputs=json.loads((O/'parent-effective-inputs.json').read_text());assert len(parent_inputs)==len(frozen)==546
delta=[(a,b) for a,b in zip(parent_inputs,frozen) if a['sha256']!=b['sha256']];assert len(delta)==2 and {Path(b['path']).name for a,b in delta}=={'bare_dispatch_guest.o','dispatch_gen.o'}
repo='/home/icasula/e1-spin-fastpath/src'
def git(*a):return subprocess.check_output(['git','-C',repo,*a],text=True).strip()
local=git('rev-parse','integration/me1');remote=git('ls-remote','origin','refs/heads/integration/me1');rh=remote.split()[0]
identity=dict(repository=repo,local_commit=local,remote=remote,tree_status=git('status','--porcelain'),remote_url=git('remote','get-url','origin'),no_synchronization=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
assert local==pre['integration_reference']['local_commit']
try: identity['ancestry_counts_local_remote']=git('rev-list','--left-right','--count',local+'...'+rh)
except subprocess.CalledProcessError:identity['ancestry']='remote object unavailable locally; no fetch performed'
identity['explanation']='Link frozen exact I02 inputs plus immutable probe and index visibility in two objects; checkout is not rebuilt; local and remote refs unchanged.'
identity['disk_free']={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']};put('repository-identity.json',identity)
assert all(identity['disk_free'][p]>40*1024**3 for p in ['/mnt/c','/mnt/v'])
T=Path(l['cwd']);assert not T.exists();T.mkdir(parents=True)
B=Path(pre['staging']['outputs']);B.mkdir(parents=True,exist_ok=True)
selected={x['name']:x for x in pre['substitution']}
for x in frozen:
 p=Path(x['path'])
 if p.suffix=='.o' and not p.name.startswith('code_'):
  src=Path(selected[p.name]['after']['path']) if p.name in selected else p
  shutil.copy2(src,T/p.name);assert sha(T/p.name)==(selected[p.name]['after']['sha256'] if p.name in selected else x['sha256'])
os.environ['DEVKITPRO']='/opt/devkitpro'
with (O/'link.log').open('w') as f:subprocess.run(l['command'],cwd=T,stdout=f,stderr=subprocess.STDOUT,check=True)
target='I03-immutable-fastpath-ME1';raw=B/(target+'.elf');final=B/(target+'-nx2.elf');mp=B/(target+'.map');nacp=B/(target+'.nacp');nro=B/(target+'.nro')
loads=[x.strip() for x in mp.read_text().splitlines() if x.startswith('LOAD ')]
expected=json.loads((O/'expected-loads.json').read_text());assert loads==expected and len(loads)==554
put('load-order-comparison.json',dict(status='PASS',count=554,ordered_exact=True))
with (O/'libgcc-patch.log').open('w') as f:subprocess.run(['python3',str(R/'out/night-20261201/I01-dispatch-control/tools/patch_replay_libgcc.py'),str(raw),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
shutil.copy2(pre['parent_nacp']['path'],nacp)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(final),str(nro),'--nacp='+str(nacp)],check=True)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'out/night-20261201/I01-dispatch-control/tools/check_nro.py'),str(nro),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
art={}
for k,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',mp),('nacp',nacp)]:
 dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
put('artifacts.json',art)
print('LINK_CHECK_NRO_PASS',art['nro'],flush=True)
