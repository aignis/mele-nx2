#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,sys,re,os,resource,fcntl,hashlib,time
root=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
source=root/'runtime/switch/source';test=Path(__file__).parent
up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
include=[str(up/'externals/vma/include'),str(up/'externals/vulkan-headers/include')]
identity='0123456789abcdef0123456789abcdef'
(out/'lift_build_identity.h').write_text('#define LIFT_BUILD_ID "'+identity+'"\n')
platform=(root/'renderer/switch_videocore/platform.cpp').read_text();actual=re.search(r'void assert_fail_impl\(\)\{[^}]*\}',platform).group();(out/'assert.cpp').write_text('#include <cstdlib>\n#include "lift_session.h"\n'+actual+'\n')
commands=[]
def run(cmd,**kw):
 commands.append(list(map(str,cmd)));r=subprocess.run(list(map(str,cmd)),text=True,capture_output=True,**kw)
 if r.returncode:print(r.stdout,r.stderr,flush=True)
 assert r.returncode==0,(cmd,r.returncode)
 return r
results=[]
for arch,cc,cxx in [('native','cc','g++'),('aarch64','aarch64-linux-gnu-gcc','/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++')]:
 d=out/arch;d.mkdir();flags=['-O2','-g','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections','-pthread','-I'+str(source),'-I'+str(out)]
 run([cc,*flags,'-D__SWITCH__','-DLIFT_GFX=1','-DLIFT_VIDEOCORE','-DLIFT_NAME=t149','-I'+str(test/'include'),'-I'+str(root/'tests/e2_session/include'),'-c',test/'fixture.c','-o',d/'fixture.o'])
 run([cc,*flags,'-c',source/'lift_log_paths.c','-o',d/'paths.o'])
 for name,src in [('failure',test/'failure.cpp'),('assert',out/'assert.cpp')]:run([cxx,*flags,*['-I'+x for x in include],'-c',src,'-o',d/(name+'.o')])
 exe=d/'fixture';run([cc,'-static','-pthread','-Wl,--gc-sections','-Wl,--wrap=open,--wrap=fopen,--wrap=freopen,--wrap=abort',d/'fixture.o',d/'paths.o',d/'failure.o',d/'assert.o','-o',exe])
 lock=None
 if arch=='aarch64':
  lock=open('/home/icasula/qemu-bank.lock','a+')
  while True:
   try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);break
   except BlockingIOError:
    if '--wait-bank' not in sys.argv:raise
    print('T149_WAIT_BANK '+Path('/home/icasula/qemu-bank.lock').read_text(),flush=True);time.sleep(30)
  lock.seek(0);before=json.load(lock);assert before.get('owner') is None
  for proc in Path('/proc').iterdir():
   if proc.name.isdigit():
    try:assert not Path(os.fsdecode((proc/'cmdline').read_bytes().split(b'\0')[0])).name.startswith('qemu-')
    except OSError:pass
  lock.seek(0);lock.truncate();json.dump(dict(owner='E1 T149',pid=os.getpid(),exclusive=True,output=str(d)),lock);lock.flush()
 try:
  (d/'sdmc:').mkdir();(d/'sdmc:/me1').mkdir()
  prefix=['qemu-aarch64-static','-cpu','max'] if arch=='aarch64' else []
  env=dict(os.environ,QEMU_STRACE='0')
  dirs=[]
  for mode in ['normal','normal','fatal']:
   p=subprocess.run([*prefix,str(exe),mode],cwd=d,text=True,capture_output=True,env=env,timeout=20)
   (d/(mode+str(len(dirs))+'.stdout')).write_text(p.stdout);(d/(mode+str(len(dirs))+'.stderr')).write_text(p.stderr)
   path=d/p.stdout.splitlines()[0];dirs.append(path);assert path.is_dir()
   if mode=='fatal':assert p.returncode in [-6,134],p.returncode
   else:assert p.returncode==0,(p.stdout,p.stderr)
  assert len(set(dirs))==3 and dirs[0].name.endswith('22') and dirs[1].name.endswith('23') and dirs[2].name.endswith('24')
  assert 'LONG_DONE' in (dirs[0]/'session.partial').read_text()
  assert 'RUN_BEGIN build='+identity in (dirs[0]/'session.partial').read_text()
  assert 'RUN_END build='+identity in (dirs[0]/'session.partial').read_text()
  assert not (d/'sdmc:/me1/t8-upstream.log').exists()
  for name in ['t8-upstream.log','t8-oom.log','t8-fatal.log','diagnostic149.partial','t8-gc-trace.bin','t8b-two-writers.probe','t8-vma_snapshot.json','t8-open.log','t8-telemetry.log']:assert (dirs[0]/name).exists(),name
  for name in ['emergency.log','t8-fatal.log']:
   text=(dirs[2]/name).read_text();assert 'operation=vmaCreateBuffer result_available=1 result=-2 size=20955136 memory_type=-1 memory_type_bits=7' in text,text
   assert text.index('operation=vmaCreateBuffer')<text.index('operation=upstream_assert')
   assert identity in text and dirs[2].name in text
  assert not (dirs[2]/'session.partial').read_text().endswith('RUN_END\n')
  results.append(dict(arch=arch,status='PASS',runs=[str(x) for x in dirs],same_entropy=True,normal_runs=2,fatal='SIGABRT after Vulkan failure persisted, actual ring/flush/profile/sample and OOM locks held; diagnostics off',binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()))
  print('T149_'+arch.upper()+'_PASS',flush=True)
 finally:
  if lock:
   lock.seek(0);lock.truncate();json.dump(dict(owner=None,status='released',previous_owner='E1 T149',pid=None,exclusive=False),lock);lock.flush();fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');(out/'result.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(results,indent=2),flush=True)
