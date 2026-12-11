#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,sys,re,os,resource,fcntl,hashlib,time
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;S=R/'runtime/switch/source';U=Path('/home/icasula/e3-t5-f952-20261123/upstream')
O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0));commands=[]
def run(cmd,**kw):
 c=list(map(str,cmd));r=subprocess.run(c,text=True,capture_output=True,**kw)
 commands.append(dict(command=c,rc=r.returncode));(O/'commands.json').write_text(json.dumps(commands,indent=2))
 assert r.returncode==0,(c,r.stdout,r.stderr)
 return r
run(['python3','-B',R/'scripts/t175_scratch_failure.py','--source',U/'src/video_core/texture_cache/tile_manager.cpp','--output',O/'overlay'])
source=(O/'overlay/src/video_core/texture_cache/tile_manager.cpp').read_text()
method=re.search(r'TileManager::ScratchBuffer TileManager::GetScratchBuffer\(u32 size\) \{.*?\n\}',source,re.S)[0]
template=(T/'method.cpp.in').read_text().replace('@METHOD@',method).replace('"../../renderer/', '"'+str(R/'renderer')+'/')
(O/'method.cpp').write_text(template)
platform=(R/'renderer/switch_videocore/platform.cpp').read_text();actual=re.search(r'void assert_fail_impl\(\)\{[^}]*\}',platform)[0];(O/'assert.cpp').write_text('#include <cstdlib>\n#include "lift_session.h"\n'+actual+'\n')
(O/'lift_build_identity.h').write_text('#define LIFT_BUILD_ID "0123456789abcdef0123456789abcdef"\n')
include=['-I'+str(S),'-I'+str(O),'-I'+str(U/'externals/vma/include'),'-I'+str(U/'externals/vulkan-headers/include')]
# Full production translation unit, using NRO16's inherited renderer flags.
sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
receipt=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/commands.json').read_text());c=next(x['command'] for x in receipt if x['name']=='platform');flags=c[1:c.index('-c')]
run([c[0],'-I'+str(O/'overlay/include'),*flags,'-c',O/'overlay/src/video_core/texture_cache/tile_manager.cpp','-o',O/'tile_manager-sdk.o'])
run([sdk+'gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-I'+str(S),'-D__SWITCH__','-c',S/'lift_session.c','-o',O/'lift_session-sdk.o'])
results=[]
for arch,cc,cxx in [('native','cc','g++'),('aarch64','aarch64-linux-gnu-gcc',sdk+'g++')]:
 if arch=='aarch64' and '--native-only' in sys.argv:continue
 d=O/arch;d.mkdir();flags=['-Wno-missing-field-initializers','-O2','-g','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-pthread',*include]
 run([cc,*flags,'-D__SWITCH__','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DLIFT_NAME=t175','-I'+str(R/'tests/t149_run_logs/include'),'-I'+str(R/'tests/e2_session/include'),'-c',T/'fixture.c','-o',d/'fixture.o'])
 run([cc,*flags,'-c',S/'lift_log_paths.c','-o',d/'paths.o'])
 for name in ['method','assert']:run([cxx,*flags,'-std=gnu++20','-D__SWITCH__','-c',O/(name+'.cpp'),'-o',d/(name+'.o')])
 exe=d/'fixture';run([cc,'-static','-pthread','-Wl,--gc-sections','-Wl,--wrap=open,--wrap=fopen,--wrap=freopen,--wrap=abort',d/'fixture.o',d/'paths.o',d/'method.o',d/'assert.o','-o',exe])
 lock=None
 if arch=='aarch64':
  lock=open('/home/icasula/qemu-bank.lock','a+')
  while True:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
   except BlockingIOError:
    assert '--wait-bank' in sys.argv,'QEMU bank busy; rerun with --wait-bank'
    print('T175_WAIT_BANK',flush=True);time.sleep(20)
  lock.seek(0);assert json.load(lock).get('owner') is None
  lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T175',pid=os.getpid(),exclusive=True,output=str(d)),lock);lock.flush()
 try:
  (d/'sdmc:').mkdir();prefix=['qemu-aarch64-static','-cpu','max'] if arch=='aarch64' else []
  cases=[]
  for index,(result,size) in enumerate([(0,4096),(-2,20955136),(-1,4294963200)]):
   proc=subprocess.run([*prefix,str(exe),str(result),str(size)],cwd=d,text=True,capture_output=True,timeout=20)
   (d/f'{index}.stdout').write_text(proc.stdout);(d/f'{index}.stderr').write_text(proc.stderr)
   lines=proc.stdout.splitlines();path=d/lines[0];observed=dict(re.findall(r'(\w+)=(-?\d+)',lines[1]));assert int(observed['size'])==size and int(observed['result'])==result
   for name in ['emergency.log','t8-fatal.log']:
    text=(path/name).read_text();failures=[l for l in text.splitlines() if 'schema=2' in l]
    if not result:assert not failures and proc.returncode==0
    else:
     assert proc.returncode in [-6,134],proc.returncode
     assert len(failures)==1
     record=dict(re.findall(r'(\w+)=(\S+)',failures[0]));assert all(record[k]==v for k,v in observed.items()),(record,observed)
     assert record['phase']=='tile_scratch' and record['operation']=='vmaCreateBuffer'
     assert record['memory_type']=='-1' and record['memory_requirements_available']=='0'
     assert record['build']=='0123456789abcdef0123456789abcdef' and record['run']==path.name
     assert text.index('schema=2')<text.index('operation=upstream_assert')<text.index('operation=abort')
   cases.append(dict(result=result,size=size,returncode=proc.returncode,observed=observed,session=str(path)))
  results.append(dict(arch=arch,status='PASS',cases=cases));print('T175_'+arch.upper()+'_PASS',flush=True)
 finally:
  if lock:
   lock.seek(0);lock.truncate();json.dump(dict(owner=None,status='released',previous_owner='E1 T175',pid=None,exclusive=False),lock);lock.flush();fcntl.flock(lock,fcntl.LOCK_UN)
(O/'result.json').write_text(json.dumps(dict(scope='Extracted exact production method; Linux filesystem and Switch stubs; not Horizon',results=results,sdk_objects=[dict(path=str(O/n),sha256=hashlib.sha256((O/n).read_bytes()).hexdigest()) for n in ['tile_manager-sdk.o','lift_session-sdk.o']]),indent=2))
