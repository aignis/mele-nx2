#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];o=r/'out/t64';o.mkdir(parents=True,exist_ok=True)
report=[]
for arch,cc,flags,run in [('host','gcc',[],[]),('aarch64','aarch64-linux-gnu-gcc',['-static'],['qemu-aarch64-static'])]:
 exe=o/('fifo-'+arch)
 cmd=[cc,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-DLIFT_AUDIO_TEST',*flags,'-I'+str(r/'tests/e2_audio/include'),'-I'+str(r/'runtime/switch/source'),str(r/'tests/t64/fifo_probe.c'),str(r/'runtime/switch/source/lift_audio_core.c'),str(r/'runtime/switch/source/lift_audio_diag.c'),'-o',str(exe)]
 subprocess.run(cmd,check=True)
 p=subprocess.run([*run,str(exe)],capture_output=True,text=True,timeout=20);(o/(arch+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
 report.append(dict(arch=arch,sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),result=p.stdout));print(arch,p.stdout,flush=True)
(o/'fifo-results.json').write_text(json.dumps(report,indent=2)+'\n')
