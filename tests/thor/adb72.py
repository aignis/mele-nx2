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
 raise RuntimeError('T935 physical gate retired: use tests/t937/thor.py --execute; startup markers alone do not prove game access')
if __name__=='__main__':main()
