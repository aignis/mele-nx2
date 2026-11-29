#!/usr/bin/env python3
"""Windows entry: wsl -d Ubuntu -- python3 /home/icasula/e2-t897-equivalence/tests/t937/thor.py
Default is offline preparation. --execute explicitly enables ADB selection/transfer/startup.
"""
import argparse,hashlib,importlib.util,json,os,re,shlex,shutil,subprocess,sys,time
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('adb72',ROOT/'tests/thor/adb72.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
sha=legacy.sha;save=legacy.save
GAME=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1')
ELF='b38627a54c60c3c211ec7e73dbc828bc0585aa3063264806a1d6391a1c256274'
def detect_adb(explicit=None):
 candidates=[Path(explicit)] if explicit else list(Path('/mnt/c/Users').glob('*/AppData/Local/Android/Sdk/platform-tools/adb.exe'))
 candidates=[x for x in candidates if x.is_file()]
 if len(candidates)!=1:raise ValueError('need exactly one existing Android/Sdk/platform-tools/adb.exe, or --adb')
 return candidates[0]
def select_device(text):
 rows=[x.split() for x in text.splitlines() if x.strip() and not x.startswith(('List of devices','*'))]
 authorized=[x[0] for x in rows if len(x)>1 and x[1]=='device']
 if len(authorized)!=1:raise ValueError('expected one authorized device; found '+str(len(authorized)))
 return authorized[0]
def manifest(root):
 root=root.resolve();files=[]
 for p in sorted(root.rglob('*')):
  if not p.is_file():continue
  if not p.resolve().is_relative_to(root):raise ValueError('resource escapes dump root')
  rel=p.relative_to(root).as_posix()
  files.append(dict(relative=rel,size=p.stat().st_size,sha256=sha(p)))
  if len(files)%100==0:print('hashed',len(files),'resources',flush=True)
 m=dict(root=str(root),files=files,bytes=sum(x['size'] for x in files),largest=max((x['size'] for x in files),default=0))
 validate_manifest(m);return m
def validate_manifest(m):
 if not m['files'] or not any(x['size']>0 for x in m['files']):raise ValueError('empty game directory')
 seen=set()
 for x in m['files']:
  rel=PurePosixPath(x['relative'])
  if rel.is_absolute() or '..' in rel.parts or str(rel) in ['.',''] or str(rel) in seen:raise ValueError('invalid resource path')
  seen.add(str(rel))
  if not re.fullmatch('[0-9a-f]{64}',x['sha256']) or x['size']<0:raise ValueError('invalid resource identity')
 return m
def validate_sources(m):
 root=Path(m['root']).resolve()
 for x in m['files']:
  p=root/x['relative']
  if not p.is_file() or p.stat().st_size!=x['size'] or not p.resolve().is_relative_to(root):raise ValueError('original missing or changed: '+str(p))
 return m
def capacity(files,available,page=4096,reserve=256*1024*1024):
 required=sum(((x['size']+page-1)//page)*page for x in files)+reserve
 if available<required:raise ValueError('insufficient remote space: required='+str(required)+' available='+str(available))
 return required
def checked_hash(observed,expected):
 if not observed.split() or observed.split()[0]!=expected:raise ValueError('SHA256 mismatch')
def assess(text,rc,timedout,opens,resources,verified):
 gates=legacy.gate(text);positive=sorted(set(opens)&set(resources))
 termination='timeout' if timedout else ('signal_or_high_exit:'+str(rc) if rc>128 else ('exit:'+str(rc)))
 faults=any(s in text for s in ['HOST_CRASH','HOST_BLOCK_FAULT','Segmentation fault','assertion failed','Assertion'])
 status='STARTUP_GAME_ACCESS_PASS' if all(gates.values()) and positive and verified and rc==0 and not timedout and not faults else ('PENDING_TIMEOUT' if timedout else 'FAIL_OR_PENDING')
 return dict(status=status,initialization=gates,game_access=dict(positive_open_paths=positive,resources_verified=verified),termination=termination,returncode=rc,signal_candidate=(rc-128 if rc>128 and not timedout else None),faults=faults,measurement='30?150 PENDING',equivalence='NOT_ASSESSED',filter_status='FILTER_NOT_VALIDATED')
class ADB:
 def __init__(self,path,out):self.path=str(path);self.out=out;self.serial=None
 def call(self,args,timeout=60,check=True):
  cmd=[self.path]+(['-s',self.serial] if self.serial else [])+args
  v=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
  with (self.out/'adb.jsonl').open('a') as f:f.write(json.dumps(dict(args=args,returncode=v.returncode,stdout=v.stdout,stderr=v.stderr))+'\n')
  if check and v.returncode:raise RuntimeError('ADB command failed: '+str(args))
  return v.stdout.strip()
 def shell(self,s,**kw):return self.call(['shell',s],**kw)
 def hostpath(self,p):return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip()
 def push(self,local,remote):self.call(['push',self.hostpath(local),remote],timeout=1200)
 def pull(self,remote,local):self.call(['pull',remote,self.hostpath(local)],timeout=120,check=True)
def transfer_one(adb,x,stage):
 remote=shlex.quote(x['remote']);old=adb.shell('sha256sum '+remote,check=False)
 if old.split() and old.split()[0]==x['sha256']:return 'verified_existing'
 source=Path(x['local']);target=stage/'payload';stage.mkdir(exist_ok=True)
 if source.stat().st_size!=x['size']:raise ValueError('source size differs from manifest')
 # At most ONE original file is staged; unlink in finally even on a failed push.
 if shutil.disk_usage(stage).free < x['size']+20_000_000_000:raise ValueError('host staging would leave less than 20GB')
 try:
  with source.open('rb') as src,target.open('wb') as dst:
   remaining=x['size']
   while remaining:
    chunk=src.read(min(1048576,remaining))
    if not chunk:raise ValueError('source shrank during staging')
    dst.write(chunk);remaining-=len(chunk)
   if src.read(1):raise ValueError('source grew during staging')
  checked_hash(sha(target),x['sha256'])
  adb.shell('mkdir -p '+shlex.quote(str(PurePosixPath(x['remote']).parent)))
  adb.push(target,x['remote'])
  checked_hash(adb.shell('sha256sum '+remote),x['sha256'])
 finally:target.unlink(missing_ok=True)
 return 'transferred_verified'
def execute(adb,c,plan,m,out):
 adb.serial=select_device(adb.call(['devices','-l']))
 save(out/'selection.json',dict(serial=adb.serial))
 pre=adb.shell('uname -m; getconf PAGESIZE; df -k /data/local/tmp; cat /proc/meminfo; cat /proc/self/cpuset; cat /proc/self/cgroup; cat /proc/self/status')
 (out/'preflight.log').write_text(pre+'\n')
 if pre.splitlines()[0]!='aarch64':raise ValueError('device architecture is not aarch64')
 page=int(adb.shell('getconf PAGESIZE'));assert page>0
 adb.shell('command -v sha256sum && command -v readlink && command -v sleep')
 game=c['env']['ME1_GAME_ROOT'];files=plan['assets']+[dict(local=str(Path(m['root'])/x['relative']),remote=game+'/'+x['relative'],sha256=x['sha256'],size=x['size']) for x in m['files']]
 inventory=[];missing=[]
 for x in files:
  old=adb.shell('sha256sum '+shlex.quote(x['remote']),check=False)
  valid=bool(old.split() and old.split()[0]==x['sha256']);inventory.append(dict(remote=x['remote'],sha256=x['sha256'],already_verified=valid))
  if not valid:missing.append(x)
 save(out/'remote-inventory.json',inventory)
 df=adb.shell('df -k /data/local/tmp');available=int(df.splitlines()[-1].split()[-3])*1024
 required=capacity(missing,available,page)
 save(out/'space.json',dict(page_bytes=page,available_bytes=available,required_bytes=required,missing_files=len(missing),largest_staged_file=max((x['size'] for x in missing),default=0),host_floor_bytes=20_000_000_000))
 for i,x in enumerate(missing):
  transfer_one(adb,x,out/'stage')
  if i%100==0:print('transferred',i+1,'of',len(missing),flush=True)
 save(out/'transfer.json',dict(verified_files=len(files),game_files=len(m['files']),manifest_sha256=sha(out/'manifest.json'),status='ALL_HASHES_VERIFIED'))
 base=c['remote_root'];run=base+'/t937-'+out.name;adb.shell('mkdir -p '+shlex.quote(base)+' && mkdir '+shlex.quote(run))
 adb.shell('chmod 700 '+shlex.quote(c['remote_binary']))
 env=shlex.join([k+'='+v for k,v in sorted(plan['environment'].items())]);seconds=int(c['seconds'])
 # Keep a separate watchdog marker: rc137 alone is a signal, never proof of timeout.
 script='cd '+shlex.quote(run)+' || exit 1; env -i PATH=/system/bin:/system/xbin '+env+' '+shlex.quote(c['remote_binary'])+' > startup.log 2>&1 & pid=$!; ( sleep '+str(seconds)+'; if kill -0 "$pid" 2>/dev/null; then echo timeout > timedout; kill -KILL "$pid"; fi ) & watchdog=$!; while kill -0 "$pid" 2>/dev/null; do for f in /proc/$pid/fd/*; do readlink "$f" 2>/dev/null; done >> opens.log; sleep 0.05; done; wait "$pid"; rc=$?; kill "$watchdog" 2>/dev/null; wait "$watchdog" 2>/dev/null; echo "$rc" > returncode; exit 0'
 (out/'launch.sh').write_text(script+'\n')
 save(out/'execution-attempt.json',dict(physical_launch_attempted=True,serial=adb.serial))
 try:adb.shell(script,timeout=seconds+45)
 finally:adb.pull(run,out/'device')
 logs=list((out/'device').rglob('startup.log'));returns=list((out/'device').rglob('returncode'));assert len(logs)==len(returns)==1,'missing logs/returncode'
 d=logs[0].parent;opens=(d/'opens.log').read_text(errors='replace').splitlines() if (d/'opens.log').exists() else []
 result=assess(logs[0].read_text(errors='replace'),int(returns[0].read_text()),(d/'timedout').exists(),opens,[game+'/'+x['relative'] for x in m['files']],True)
 result.update(physical_execution=True,serial=adb.serial,log_sha256=sha(logs[0]));save(out/'result.json',result);return result

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--adb',type=Path);p.add_argument('--out',type=Path);p.add_argument('--manifest',type=Path,default=ROOT/'out/t937/manifest.json');p.add_argument('--game-root',type=Path,default=GAME);a=p.parse_args()
 if shutil.disk_usage('/mnt/c').free<20_000_000_000:raise ValueError('C: below 20GB; paused')
 adb=detect_adb(a.adb)
 out=a.out or Path('/mnt/c/Users/halco/AppData/Local/Temp')/time.strftime('t937-%Y%m%d-%H%M%S');assert out.is_absolute() and str(out).startswith('/mnt/')
 out.mkdir(parents=True,exist_ok=False)
 save(out/'receipt.json',dict(status='PENDING_PREPARATION',physical_execution=False))
 try:
  if a.manifest.exists():m=validate_manifest(json.loads(a.manifest.read_text()));assert Path(m['root']).resolve()==a.game_root.resolve()
  else:
   m=manifest(a.game_root);a.manifest.parent.mkdir(parents=True,exist_ok=True);save(a.manifest,m)
  validate_sources(m)
  save(out/'manifest.json',m)
  c=json.loads((ROOT/'out/t935/thor.json').read_text());plan=legacy.prepare(c);assert plan['assets'][0]['sha256']==ELF
  save(out/'config.json',c);save(out/'plan.json',plan)
  required=capacity(plan['assets']+[dict(size=x['size']) for x in m['files']],10**18)
  receipt=dict(status='PREPARED_OFFLINE_PHYSICAL_PENDING',physical_execution=False,adb=str(adb),adb_sha256=sha(adb),binary_sha256=ELF,manifest_sha256=sha(out/'manifest.json'),game_files=len(m['files']),game_bytes=m['bytes'],required_remote_empty_bytes=required,max_staging_bytes=max(m['largest'],*(x['size'] for x in plan['assets'])),game_root=c['env']['ME1_GAME_ROOT'],initialization='PENDING',game_access='PENDING',measurement='30?150 PENDING',equivalence='NOT_ASSESSED',filter_status='FILTER_NOT_VALIDATED',host_free_bytes=shutil.disk_usage('/mnt/c').free,task='T937',previous_physical_gates='T934/T935 PENDING',t935_receipt_sha256=sha(ROOT/'out/t935/receipt.json'),t933_receipt_sha256=sha(Path('/home/icasula/e1-t933-game-root/out/t933/receipt.json')),config_sha256=sha(out/'config.json'))
  save(out/'receipt.json',receipt)
  if a.execute:
   result=execute(ADB(adb,out),c,plan,m,out);receipt.update(status=result['status'],physical_execution=True);save(out/'receipt.json',receipt)
   if result['status']!='STARTUP_GAME_ACCESS_PASS':raise RuntimeError(result['status'])
  print(receipt['status'],out,flush=True)
 except Exception as exc:
  save(out/'failure.json',dict(status='FAIL_OR_PENDING',error=str(exc)))
  rec=json.loads((out/'receipt.json').read_text());rec.update(status=(json.loads((out/'result.json').read_text())['status'] if (out/'result.json').exists() else 'FAIL_OR_PENDING'),error=str(exc),physical_launch_attempted=(out/'execution-attempt.json').exists());save(out/'receipt.json',rec);raise
if __name__=='__main__':main()
