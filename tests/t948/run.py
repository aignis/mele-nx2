"""Reproduce real guest ABI rejection on 82 and acceptance/mixing on the candidate.
Only the AudioOut sink and existing observation callbacks are stubbed; runtime mixer is real.
Position is persisted by upstream, not spatialized by its current stereo mixer.
"""
from pathlib import Path
import hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'out/t948';OUT.mkdir(parents=True,exist_ok=True)
SRC=ROOT/'runtime/switch/source'
BASE='537f07ae2959607d693e3741b82d5e6b9309d77f'
commands=[]
def run(cmd,label,**kw):
 commands.append(cmd)
 p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60,**kw)
 (OUT/(label+'.log')).write_text(p.stdout)
 if p.returncode:raise RuntimeError(f'{label}: {p.returncode}; see log')
 return p.stdout
assert shutil.disk_usage('/mnt/c').free>=20*1024**3
free_before=shutil.disk_usage('/mnt/c').free
base=OUT/'base';base.mkdir(exist_ok=True)
for p in SRC.glob('lift_audio3d*'):
 (base/p.name).write_bytes(subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':runtime/switch/source/'+p.name]))
for n in ['lift_hle_io.h','lift_audio_timing.h','lift_audio_cadence.h']:shutil.copy2(SRC/n,base/n)
tool=Path(os.environ.get('AUDIO3D_CROSS_ROOT','/home/icasula/e3-t235-arm-toolchain/root/usr'))
cross=[str(tool/'bin/aarch64-linux-gnu-g++-13'),'-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/bin/','-B/usr/aarch64-linux-gnu/lib/','-isystem','/usr/aarch64-linux-gnu/include']
results={}
for name,cc,exec_prefix in [('native',['g++'],[]),('qemu',cross,['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
 for variant,src,defs in [('base82',base,['-DEXPECT_OLD_REJECTION']),('candidate',SRC,[])]:
  binary=OUT/(name+'-'+variant)
  cmd=cc+['-O2','-Wall','-Wextra','-Werror','-std=c++20','-fno-exceptions','-pthread','-I'+str(src)]+defs+[str(ROOT/'tests/t948/test.cpp')]
  if name=='qemu':cmd+=['-L'+str(tool/'lib/gcc-cross/aarch64-linux-gnu/13'),'-L/usr/aarch64-linux-gnu/lib']
  run(cmd+['-o',str(binary)],name+'-'+variant+'-build')
  results[name+'-'+variant]=run(exec_prefix+[str(binary)],name+'-'+variant+'-run').strip()
# Existing full HLE / device regressions, including video AudioOut. No runtime stubs added.
results['existing_audio']=run(['bash',str(ROOT/'tests/t55_audio/run.sh')],'existing-audio')
# Compile just the changed Switch TU under exact82 flags; do not link an NRO.
build=OUT/'build-82-image-oom-diag-ME1';build.mkdir(exist_ok=True)
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64')
env['PATH']='/opt/devkitpro/devkitA64/bin:'+env['PATH']
make=['make','-n','-C',str(build),'-f',str(ROOT/'runtime/switch/Makefile.runtime-lift'),'TOPDIR='+str(ROOT/'runtime/switch'),'ROOT='+str(ROOT),'GFX=1','GFX_BACKEND=videocore','GFX_TARGET=82-image-oom-diag-ME1','ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','lift_audio3d.o']
import shlex
line=next(l for l in run(make,'switch-dry',env=env).splitlines() if ' -c ' in l and 'lift_audio3d.cpp' in l)
cmd=shlex.split(line);run(cmd,'switch-build',cwd=build,env=env)
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h',str(build/'lift_audio3d.o')],'switch-elf')
delivery=OUT/'delivery';delivery.mkdir(exist_ok=True)
for n in ['lift_audio3d.cpp','lift_audio3d_upstream.h','lift_audio3d_upstream.inc']:shutil.copy2(SRC/n,delivery/n)
shutil.copy2(build/'lift_audio3d.o',delivery/'lift_audio3d.o')
guest=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_135.s')
window='\n'.join(guest.read_text().splitlines()[75128:75689])+'\n'
(OUT/'guest-vector.s').write_text(window)
unchanged={}
for name in ['lift_hle_io.c','lift_audio_sw2.c','lift_audio_core.c','lift_audio3d_upstream.inc']:
 data=(SRC/name).read_bytes();original=subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':runtime/switch/source/'+name])
 assert data==original
 unchanged[name]=hashlib.sha256(data).hexdigest()
receipt={'guest_window_sha256':hashlib.sha256(window.encode()).hexdigest(),'guest_attributes':[[1,24],[3,12],[5,4],[4,4],[2,4]],'unchanged_runtime':unchanged,'base':BASE,'results':results,'position':'Stored under ID3; upstream stereo mixer has no spatialization','physical_audio_validated':False,'crash_resolved':False,'free_before':free_before,'free_after':shutil.disk_usage('/mnt/c').free,'files':{str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in delivery.iterdir()}}
(OUT/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');(OUT/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
