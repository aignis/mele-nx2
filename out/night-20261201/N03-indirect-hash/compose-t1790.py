from pathlib import Path
import json,hashlib,subprocess,shutil,os,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N03-indirect-hash'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2))
pre=json.loads((O/'preflight.json').read_text()); frozen=json.loads((O/'frozen-inputs.json').read_text());l=json.loads((O/'link-command.json').read_text())
for x in frozen+pre['tool_identities']+[pre['recipe'],pre['frozen_inputs'],pre['link_command'],pre['corpus_response']]+pre['parent_evidence']+pre['reusable_producer_evidence']:
 assert sha(x['path'])==x['sha256'],x['path']
repo='/home/icasula/e1-spin-fastpath/src'
def git(*a):return subprocess.check_output(['git','-C',repo,*a],text=True).strip()
local=git('rev-parse','integration/me1');remote=git('ls-remote','origin','refs/heads/integration/me1');rh=remote.split()[0]
identity=dict(repository=repo,local_commit=local,remote=remote,tree_status=git('status','--porcelain'),remote_url=git('remote','get-url','origin'),no_synchronization=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
assert local==pre['integration_reference']['local_commit']
try: identity['ancestry_counts_local_remote']=git('rev-list','--left-right','--count',local+'...'+rh)
except subprocess.CalledProcessError:identity['ancestry']='remote object unavailable locally; no fetch performed'
identity['explanation']='Link frozen parent N02 inputs, not checkout rebuild; local integration stays at preflight commit; remote differs and neither is moved.'
identity['disk_free']={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']};put('repository-identity.json',identity)
assert all(identity['disk_free'][p]>40*1024**3 for p in ['/mnt/c','/mnt/v'])
T=Path(l['cwd']);assert not T.exists();T.mkdir(parents=True)
B=Path('/mnt/v/masseffect/build/t1785-N03');B.mkdir(parents=True,exist_ok=True)
selected=pre['substitution'][0]
for x in frozen:
 p=Path(x['path'])
 if p.suffix=='.o' and not p.name.startswith('code_'):
  src=Path(selected['after']['path']) if p.name=='dispatch_gen.o' else p
  shutil.copy2(src,T/p.name);assert sha(T/p.name)==(selected['after']['sha256'] if p.name=='dispatch_gen.o' else x['sha256'])
os.environ['DEVKITPRO']='/opt/devkitpro'
with (O/'link.log').open('w') as f:subprocess.run(l['command'],cwd=T,stdout=f,stderr=subprocess.STDOUT,check=True)
target='N03-indirect-hash-ME1';raw=B/(target+'.elf');final=B/(target+'-nx2.elf');mp=B/(target+'.map');nacp=B/(target+'.nacp');nro=B/(target+'.nro')
loads=[x.strip() for x in mp.read_text().splitlines() if x.startswith('LOAD ')]
expected=json.loads((O/'expected-loads.json').read_text());assert loads==expected and len(loads)==554
put('load-order-comparison.json',dict(status='PASS',count=554,ordered_exact=True))
with (O/'libgcc-patch.log').open('w') as f:subprocess.run(['python3',str(O/'tools/patch_replay_libgcc.py'),str(raw),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
shutil.copy2(R/pre['parent_nacp']['path'],nacp)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(final),str(nro),'--nacp='+str(nacp)],check=True)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(O/'tools/check_nro.py'),str(nro),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
art={}
for k,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',mp),('nacp',nacp)]:
 dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
put('artifacts.json',art)
print('LINK_CHECK_NRO_PASS',art['nro'],flush=True)
