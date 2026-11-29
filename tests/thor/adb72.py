#!/usr/bin/env python3
"""Native Thor startup gate. --plan and --self-test never invoke adb.
Example: python3 tests/thor/adb72.py --config /absolute/thor.json --out /absolute/new-run --plan
Remove --plan only after E1 supplies native binary and absolute runtime paths.
"""
import argparse, hashlib, json, re, shlex, subprocess, sys, shutil
from pathlib import Path, PurePosixPath
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def absolute(s):
 if not PurePosixPath(s).is_absolute() or '..' in PurePosixPath(s).parts:raise ValueError('absolute normalized remote path required: '+s)
 return s
def gate(text):
 return dict(link=bool(re.search(r'^HOST_LINK_OK\s*$',text,re.M)),arena=bool(re.search(r'^HOST_ARENA_MAP rc=0(?:\s|$)',text,re.M)),image=bool(re.search(r'^HOST_IMAGE_LOAD bytes=41426944(?:\s|$)',text,re.M)))
def prepare(c):
 build=Path(c['build']);assert build.is_absolute()
 b=json.loads(build.read_text());assert b['t84_mode']=='passive' and b['capture_protocol']=='t897-capture-v1'
 source=Path(c['source_command']);assert source.is_absolute()
 command=json.loads(source.read_text())['command'];env={}
 for i,x in enumerate(command[:-1]):
  if x=='-E':
   k,v=command[i+1].split('=',1);env[k]=v
 env.pop('ME1_SAMPLE_MS',None)
 env.update(T84_MODE='passive',T899_CAPTURE='1',T923_HLE_COUNTS='0')
 env.update(c.get('env',{}))
 assert env['ME1_FAST_HLE']=='1' and env['ME1_FAST_TIER2']=='0' and env['T84_SEED']=='101'
 assert env['T84_MODE']=='passive' and 'ME1_SAMPLE_MS' not in env
 env['ME1_GUEST_IMAGE']=absolute(c['remote_image'])
 for k,v in env.items():
  assert re.fullmatch('[A-Z][A-Z0-9_]*',k)
  if v.startswith('/'):absolute(v)
 assets=[]
 for key,remote,expected in [('binary','remote_binary','binary_sha256'),('image','remote_image','image_sha256')]:
  local=Path(b[key]);assert local.is_absolute() and sha(local)==b[expected]
  if key=='image':assert local.stat().st_size==41426944
  assets.append(dict(local=str(local),remote=absolute(c[remote]),sha256=b[expected],size=local.stat().st_size))
 for f in c.get('remote_files',[]):
  absolute(f['remote']);assert re.fullmatch('[0-9a-f]{64}',f['sha256'])
 base=absolute(c['remote_root']);assert all(x['remote'].startswith(base+'/') for x in assets)
 seconds=int(c.get('seconds',30));assert 1<=seconds<=120
 launch='cd '+shlex.quote(base)+' && timeout -s KILL '+str(seconds)+' env -i PATH=/system/bin:/system/xbin '+shlex.join([k+'='+v for k,v in sorted(env.items())])+ ' '+shlex.quote(c['remote_binary'])+' > startup.log 2>&1; rc=$?; echo "$rc" > returncode; exit 0'
 return dict(assets=assets,environment=env,launch=launch,build_sha256=sha(build),source_command_sha256=sha(source),runner_reference_sha256=sha(ROOT/'tests/t886/run72.py'),observer_sha256=sha(ROOT/'tests/t886/observe.c'),pending='physical startup and 30?150; equivalence not assessed')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path);p.add_argument('--out',type=Path);p.add_argument('--plan',action='store_true');p.add_argument('--self-test',action='store_true');a=p.parse_args()
 if a.self_test:
  good='HOST_LINK_OK\nHOST_ARENA_MAP rc=0 size=x\nHOST_IMAGE_LOAD bytes=41426944\n'
  assert all(gate(good).values())
  for old,new in [('rc=0','rc=-1'),('41426944','414269440'),('HOST_LINK_OK','XHOST_LINK_OK')]:assert not all(gate(good.replace(old,new)).values())
  print('PASS offline marker gates; no adb, build or device');return
 assert a.config and a.out and a.config.is_absolute() and a.out.is_absolute()
 c=json.loads(a.config.read_text());plan=prepare(c);a.out.mkdir(parents=True,exist_ok=False);save(a.out/'plan.json',plan)
 if a.plan:print('PREPARED_OFFLINE; no physical execution; 30?150 pending');return
 assert c.get('serial') and c['serial']!='REPLACE_WITH_THOR_SERIAL','explicit device serial required'
 adb=[c.get('adb','adb'),'-s',c['serial']]
 windows_adb=adb[0].lower().endswith('.exe')
 def adbpath(p):
  return subprocess.check_output(['wslpath','-w',str(p)],text=True).strip() if windows_adb else str(p)
 if windows_adb:assert str(a.out).startswith('/mnt/'),'Windows adb requires output on Windows drive'
 def call(args,timeout=60,check=True):
  v=subprocess.run(adb+args,capture_output=True,text=True,timeout=timeout)
  with (a.out/'adb.log').open('a') as f:f.write(json.dumps(dict(args=args,rc=v.returncode,stdout=v.stdout,stderr=v.stderr))+'\n')
  if check and v.returncode:raise RuntimeError('ADB failed: '+str(args))
  return v.stdout.strip()
 def shell(s,**kw):return call(['shell',s],**kw)
 assert call(['get-state'])=='device'
 pre=shell("uname -m; getprop ro.product.cpu.abilist; getconf PAGESIZE; df -k /data/local/tmp; cat /proc/meminfo; cat /proc/self/cpuset; cat /proc/self/cgroup; cat /proc/self/status")
 (a.out/'preflight.log').write_text(pre+'\n');assert pre.splitlines()[0]=='aarch64'
 # Fail closed on required tools before transferring anything.
 shell('command -v timeout && command -v sha256sum && command -v getconf')
 base=shlex.quote(c['remote_root']);shell('mkdir -p '+base)
 if 'ME1_GAME_ROOT' in c.get('env',{}):shell('test -d '+shlex.quote(absolute(c['env']['ME1_GAME_ROOT']))+' && test -r '+shlex.quote(c['env']['ME1_GAME_ROOT']))
 remote_run=absolute(c['remote_root']+'/run-'+a.out.name)
 shell('mkdir '+shlex.quote(remote_run)) # exclusive evidence directory
 for x in plan['assets']:
  q=shlex.quote(x['remote']);shell('mkdir -p '+shlex.quote(str(PurePosixPath(x['remote']).parent)))
  old=shell('sha256sum '+q,check=False)
  if not old.startswith(x['sha256']+' '):
   local=x['local']
   if windows_adb:
    stage=a.out/'transfer';stage.mkdir(exist_ok=True);target=stage/Path(local).name;shutil.copyfile(local,target);local=adbpath(target)
   call(['push',local,x['remote']],timeout=600)
  assert shell('sha256sum '+q).split()[0]==x['sha256']
 for f in c.get('remote_files',[]):assert shell('sha256sum '+shlex.quote(f['remote'])).split()[0]==f['sha256']
 shell('chmod 700 '+shlex.quote(c['remote_binary']))
 launch=plan['launch'].replace('cd '+base+' &&','cd '+shlex.quote(remote_run)+' &&',1)
 # Device timeout bounds guest even if the host ADB connection is interrupted.
 try:shell(launch,timeout=int(c.get('seconds',30))+30)
 finally:
  call(['pull',remote_run,adbpath(a.out/'device')],timeout=120,check=False)
 logs=list((a.out/'device').rglob('startup.log'));returns=list((a.out/'device').rglob('returncode'))
 assert len(logs)==len(returns)==1,'missing physical logs or return code'
 text=logs[0].read_text(errors='replace');g=gate(text);rc=int(returns[0].read_text().strip())
 faults=[x for x in ['HOST_BLOCK_FAULT','HOST_CRASH','Segmentation fault','Assertion','assertion failed'] if x in text]
 result=dict(gates=g,faults=faults,returncode=rc,status='STARTUP_GATE_PASS' if all(g.values()) and not faults and rc in [0,137,124] else 'STARTUP_GATE_FAIL',physical_execution=True,measurement='30?150 pending',equivalence='NOT_ASSESSED',log_sha256=sha(logs[0]))
 save(a.out/'result.json',result);print(result['status']);sys.exit(0 if result['status']=='STARTUP_GATE_PASS' else 1)
if __name__=='__main__':main()
