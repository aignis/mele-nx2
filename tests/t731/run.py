#!/usr/bin/env python3
from pathlib import Path
import subprocess,shutil,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t731';o.mkdir(parents=True,exist_ok=True);s=r/'runtime/switch/source'
report=[]
cross=shutil.which('aarch64-linux-gnu-g++') or '/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/bin/aarch64-linux-gnu-g++-13'
for arch,cc,cxx,pre in [('host','gcc','g++',[]),('aarch64','aarch64-linux-gnu-gcc',cross,['qemu-aarch64-static'])]:
 b=o/arch;b.mkdir(exist_ok=True)
 extra=['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13','-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include'] if pre else []
 flags=extra+['-O2','-g','-Wall','-Wextra','-Werror','-pthread','-DME1_AUDIO','-DME1_IO_NO_MAILBOX','-DLIFT_AUDIO_TEST','-DEXPECT_MIX','-DAUDIO_BACKEND_SOURCE="'+str(s/'lift_audio_sw2.c')+'"','-I'+str(s),'-I'+str(r/'tests/e2_audio/include'),'-ffunction-sections','-fdata-sections']
 objs=[]
 for f in [r/'tests/t731/timing.c',*[s/(n+'.c') for n in ['lift_hle_io','lift_audio_core','lift_audio_diag','lift_rumble']],s/'lift_audio3d.cpp']:
  obj=b/(f.stem+'.o');cpp=f.suffix=='.cpp';subprocess.run([cxx if cpp else cc,*flags,*(['-std=c++20','-fno-exceptions'] if cpp else ['-std=gnu11']),'-c',str(f),'-o',str(obj)],check=True);objs.append(str(obj))
 exe=b/'mix';subprocess.run([cxx,*extra,*objs,'-pthread','-Wl,--gc-sections','-Wl,--wrap=me1_audio_native_output',*(['-static'] if pre else []),'-o',str(exe)],check=True)
 for mode in range(13):
  p=subprocess.run([*pre,str(exe),str(mode)],capture_output=True,text=True,timeout=20);(b/(str(mode)+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stdout+p.stderr
  print(arch,mode,p.stdout.strip().splitlines()[-1],flush=True)
 report.append(dict(arch=arch,sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),modes=13))
(o/'results.json').write_text(json.dumps(report,indent=2)+chr(10))