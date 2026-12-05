"""Isolate known T1749 dependencies; never modify historical producer files."""
from pathlib import Path
import sys,json,hashlib,subprocess,tarfile,io,importlib.util,shutil
R=Path('/mnt/v/masseffect/me1-sw2'); S=Path(sys.argv[1]); commit=sys.argv[2]; W=Path('/tmp/me1-build/t1743-blackbox'); O=R/'out/night-20261201/renderer-lab/blackbox';O.mkdir(exist_ok=True);W.mkdir(parents=True,exist_ok=True)
j=json.loads((S/'scripts/t1749/inputs.json').read_text());changes=json.loads((S/'scripts/t1743_blackbox/changes.json').read_text());files=j['files'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
repo='/mnt/v/masseffect/me1-sw2'
assert sha(R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a')=='1bd38d9098b9bd60d4c29809362b3e9509833eef2ef61ae57510741241a5f671'
cache={};oids={}
for line in subprocess.check_output(['git','-C',repo,'ls-tree','-r',commit,'scripts/t1749/frozen','scripts/t1743_blackbox']).decode().splitlines():
 meta,path=line.split('\t');oids[path]=meta.split()[2]
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',repo,'archive',commit,'scripts/t1749/frozen','scripts/t1743_blackbox']))) as tar:
 for m in tar:
  if m.isfile(): cache[m.name]=(oids[m.name],hashlib.sha256(tar.extractfile(m).read()).hexdigest())

def target(p):
 return str(W/'tree'/p.lstrip('/')) if p.startswith(('/home/','/mnt/')) else p
mapping={}
for key,f in files.items():
 dst=Path(target(key))
 if f['project']:
  gp=changes.get(key,f['git_path']);src=S/gp;assert sha(src)==cache[gp][1],gp
  dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);mapping[str(dst)]=gp
 elif target(key)!=key:
  assert sha(Path(key))==f['sha256'];dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(key,dst)
# Put the new API/state beside all modified includers (quote lookup first).
for key in changes:
 for name in ('renderer_lab_v1.h','renderer_lab_state.h','renderer_lab_impl.h'):
  gp='scripts/t1743_blackbox/'+name;src=S/gp;assert sha(src)==cache[gp][1];dst=Path(target(key)).parent/name;shutil.copyfile(src,dst);mapping[str(dst)]=gp
spec=importlib.util.spec_from_file_location('receipt',S/'scripts/t1749/compile_with_receipt.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
orig=mod._git_blob_info
mod._git_blob_info=lambda r,c,p:cache[p] if c==commit and p in cache else orig(r,c,p)
results=[]
for row in j['units']:
 if not any(k in changes for k in row['dependencies']):continue
 if not any(k in changes for k in row['dependencies']):continue
 name=row['member'];cmd=[]
 for arg in row['command']:
  cmd.append('-I'+target(arg[2:]) if arg.startswith('-I') else target(arg))
 obj=W/name;dep=W/(name+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 sources=[];headers=[];local=[]
 for key in row['dependencies']:
  p=target(key)
  if p in mapping:(sources if key==row['source'] else headers).append((mapping[p],p))
  else:local.append(p)
 for key in changes:
  if key not in row['dependencies']:continue
  for n in ('renderer_lab_v1.h','renderer_lab_state.h','renderer_lab_impl.h'):
   p=str(Path(target(key)).parent/n)
   if (mapping[p],p) not in headers:headers.append((mapping[p],p))
 receipt,rc,stdout,stderr=mod.compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=repo,source_commit=commit,sources=sources,headers=headers,local_headers=local,depfile=str(dep),depfile_repo_root='/tmp/t1743-blackbox-no-auto-map')
 (O/(name+'.log')).write_text(stdout+stderr)
 if rc:raise RuntimeError('compile failed '+name+' '+stderr[-2200:])
 # Fail closed for project headers accidentally pulled from historical paths.
 actual=mod.parse_depfile(str(dep))
 for p in actual:
  if p.startswith(('/home/','/mnt/')):raise AssertionError('escaped isolated tree '+p)
 for e in receipt['sources']+receipt['headers']:
  assert e['sha256_before']==e['sha256_after'],e
  if e['origin']=='git':assert e['git_blob_sha256']==e['sha256_before'],e
 shutil.copyfile(obj,O/name);shutil.copyfile(dep,O/(name+'.d'))
 results.append(dict(member=name,sha256=sha(obj),base_sha256=row['expected_sha256'],object=str((O/name).relative_to(R)),receipt=str((O/(name+'.receipt.json')).relative_to(R)),duration_s=receipt['duration_s']))
 print(name,'OK',flush=True)
 (O/'objects.json').write_text(json.dumps(dict(commit=commit,objects=results),indent=2))
