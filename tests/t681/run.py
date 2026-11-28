#!/usr/bin/env python3
from pathlib import Path
import subprocess,shutil,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t681';o.mkdir(parents=True,exist_ok=True);s=r/'runtime/switch/source'
report=[]
cross=shutil.which('aarch64-linux-gnu-g++') or '/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/bin/aarch64-linux-gnu-g++-13'
for arch,cc,cxx,pre in [('host','gcc','g++',[]),('aarch64','aarch64-linux-gnu-gcc',cross,['qemu-aarch64-static'])]:
 b=o/arch;b.mkdir(exist_ok=True)
 extra=['-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-B/usr/aarch64-linux-gnu/lib/','-L/home/icasula/e1-t670-audio-lock/out/t670/toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13','-L/usr/aarch64-linux-gnu/lib','-isystem','/usr/aarch64-linux-gnu/include'] if pre else []
 flags=extra+['-O2','-g','-Wall','-Wextra','-Werror','-pthread','-DME1_AUDIO','-DME1_IO_NO_MAILBOX','-DLIFT_AUDIO_TEST','-DEXPECT_MIX','-DAUDIO_BACKEND_SOURCE="'+str(s/'lift_audio_sw2.c')+'"','-I'+str(s),'-I'+str(r/'tests/e2_audio/include'),'-ffunction-sections','-fdata-sections']
 objs=[]
 for f in [r/'tests/t681/mix_contract.c',*[s/(n+'.c') for n in ['lift_hle_io','lift_audio_core','lift_audio_diag','lift_rumble']],s/'lift_audio3d.cpp']:
  obj=b/(f.stem+'.o');cpp=f.suffix=='.cpp';subprocess.run([cxx if cpp else cc,*flags,*(['-std=c++20','-fno-exceptions'] if cpp else ['-std=gnu11']),'-c',str(f),'-o',str(obj)],check=True);objs.append(str(obj))
 exe=b/'mix';subprocess.run([cxx,*extra,*objs,'-pthread','-Wl,--gc-sections',*(['-static'] if pre else []),'-o',str(exe)],check=True)
 for mode in range(4):
  p=subprocess.run([*pre,str(exe),str(mode)],capture_output=True,text=True,timeout=20);(b/(str(mode)+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stdout+p.stderr
  print(arch,mode,p.stdout.strip(),flush=True)
 # Reuse the real-worker close/reopen and backend-failure regression on both CPUs.
 device_objs=[]
 for source in [r/'tests/t55_audio/test_device.c',r/'tests/t55_audio/console_probe.c',s/'lift_audio_sw2.c']:
  obj=b/(source.stem+'.o');subprocess.run([cc,*flags,'-std=gnu11','-c',str(source),'-o',str(obj)],check=True);device_objs.append(str(obj))
 device=b/'reopen';subprocess.run([cxx,*extra,*device_objs,*objs[1:],'-pthread','-Wl,--gc-sections',*(['-static'] if pre else []),'-o',str(device)],check=True)
 for fail in [False,True]:
  import os
  env=os.environ.copy()
  if fail:env['AUDIO_FAIL']='1'
  p=subprocess.run([*pre,str(device)],capture_output=True,text=True,env=env,timeout=20);(b/('reopen-'+str(fail)+'.log')).write_text(p.stdout+p.stderr);assert not p.returncode,p.stdout+p.stderr
  print(arch,'reopen/failure',fail,p.stdout.strip(),flush=True)
 report.append(dict(arch=arch,sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),modes=4))
(o/'results.json').write_text(json.dumps(report,indent=2)+chr(10))