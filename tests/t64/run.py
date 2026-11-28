#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t64';o.mkdir(parents=True,exist_ok=True)
report=[]
base=o/'base64.c';base.write_bytes(subprocess.check_output(['git','-C',str(r),'show','b68c1e18:runtime/switch/source/lift_audio_sw2.c']))
for arch,cc,flags,run in [('host','gcc',[],[]),('aarch64','aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
 for variant,source,defs in [('base64',base,[]),('fixed',r/'runtime/switch/source/lift_audio_sw2.c',['-DEXPECT_MIX'])]:
  exe=o/('fifo-'+arch+'-'+variant)
  cmd=[cc,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-DLIFT_AUDIO_TEST',*flags,*defs,'-DAUDIO_BACKEND_SOURCE="'+str(source)+'"','-I'+str(r/'tests/e2_audio/include'),'-I'+str(r/'runtime/switch/source'),str(r/'tests/t64/fifo_probe.c'),str(r/'runtime/switch/source/lift_audio_core.c'),str(r/'runtime/switch/source/lift_audio_diag.c'),'-o',str(exe)]
  subprocess.run(cmd,check=True)
  p=subprocess.run([*run,str(exe)],capture_output=True,text=True,timeout=20);(o/(arch+'-'+variant+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
  report.append(dict(arch=arch,variant=variant,sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),result=p.stdout));print(arch,p.stdout,flush=True)
(o/'fifo-results.json').write_text(json.dumps(report,indent=2)+'\n')
