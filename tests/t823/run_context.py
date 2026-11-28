"""Differential helper/cache consumer with four real OS TLS owners and poisoned host return."""
from pathlib import Path
import subprocess,json,hashlib,signal
r=Path(__file__).resolve().parents[2];out=r/'out/t823/final/context';out.mkdir(parents=True,exist_ok=True)
reports=[]
for mode in ['control','candidate','stale-negative']:
 cmd=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-O2','-DLIFT_CONTEXT_POISON','-DLIFT_CONTEXT_ASSERT','-I'+str(r/'runtime/bare')]
 if mode=='control':cmd+=['-DCONTROL']
 if mode=='stale-negative':
  broken=(r/'runtime/bare/trampoline.S').read_text().replace('    LIFT_REFRESH_CONTEXT','    ldr x18,[sp,#816]')
  (out/'stale.S').write_text(broken)
 cmd += [str(r/x) for x in ['tests/t823/context.c','tests/t823/context.S','runtime/bare/trampoline.S','runtime/bare/threads.S','runtime/bare/guest_context.c','runtime/bare/guest_context.S']]+['-o',str(out/mode)]
 if mode=='control':
  base=Path('/home/icasula/e2-t735-nro70-audio-observable')
  cmd=[str(base/Path(x).relative_to(r)) if str(x).startswith(str(r/'runtime')) else ('-I'+str(base/'runtime/bare') if x=='-I'+str(r/'runtime/bare') else x) for x in cmd]
 if mode=='stale-negative':cmd=[str(out/'stale.S') if x==str(r/'runtime/bare/trampoline.S') else x for x in cmd]
 x=subprocess.run(cmd,capture_output=True,text=True);(out/(mode+'-build.log')).write_text(x.stdout+x.stderr);assert x.returncode==0
 x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(out/mode)],capture_output=True,text=True,timeout=30);(out/(mode+'.log')).write_text(x.stdout+x.stderr);assert (x.returncode==-signal.SIGTRAP if mode=='stale-negative' else x.returncode==0),(mode,x.returncode)
 reports.append(dict(mode=mode,rc=x.returncode,stdout=x.stdout,exe_sha256=hashlib.sha256((out/mode).read_bytes()).hexdigest(),command=cmd));print(mode,x.stdout.strip())
assert reports[0]['stdout']==reports[1]['stdout']
(out/'results.json').write_text(json.dumps(reports,indent=2))
