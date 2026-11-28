from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t868';out.mkdir(parents=True,exist_ok=True);commands=[];results=[]
def run(cmd,**kwargs):
 commands.append(cmd);x=subprocess.run(cmd,text=True,capture_output=True,timeout=45,**kwargs);results.append(dict(command=cmd,rc=x.returncode,stdout=x.stdout,stderr=x.stderr));assert x.returncode==0,(cmd,x.stdout,x.stderr);return x
common=['aarch64-linux-gnu-gcc','-static','-no-pie','-pthread','-O2','-Wall','-Wextra','-Werror','-DLIFT_BOUNDARY_DIAG','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source')]
for name in ['stress','sampler']:
 src=[r/'tests/t868'/f'{name}.c',r/'tests/t868/stress.S',r/'runtime/bare/guest_context.S',r/'runtime/bare/guest_context.c']
 if name=='sampler':src+=[r/'runtime/switch/source/lift_session.c']
 exe=out/name;run(common+list(map(str,src))+['-o',str(exe)])
 for mode in (['','0','1'] if name=='stress' else ['0','1']):
  dest=out/(name+'-mode'+mode);dest.mkdir(exist_ok=False)
  x=run(['qemu-aarch64-static','-cpu','max',str(exe)]+([mode] if mode else []),cwd=dest)
  print(x.stdout.strip())
  if name=='sampler':
   text=(dest/'telemetry.log').read_text();assert text.count('BOUNDARY_STALL')==1 and 'pc_kind=last_known_host_boundary' in text and 'tag=55' in text and 'execution_current=unknown' in text
(out/'verify-results.json').write_text(json.dumps(dict(results=results,commands=commands),indent=2))
