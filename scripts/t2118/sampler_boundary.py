"""Reproduce the next unchecked sampler metadata boundary under ASan."""
from pathlib import Path
import subprocess,json,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');W=Path('/tmp/me1-build/t2118-sampler');W.mkdir(parents=True,exist_ok=True)
c=json.loads((O/'t2121-host-result.json').read_text())['command'];flags=[];skip=False
for x in c[1:]:
 if skip:skip=False;continue
 if x=='-o':skip=True;continue
 if x.endswith(('.cpp','.a')) or x.startswith('-O'):continue
 flags.append(x)
cmd=[c[0],'-I'+str(O/'candidate'),*flags,'-O1','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(O/'sampler_boundary.cpp'),'/home/icasula/e3-t5-f952-20261123/build/externals/spdlog/libspdlog.a','/home/icasula/e3-t5-f952-20261123/build/_deps/fmt-build/libfmt.a','-o',str(W/'sampler_boundary')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'sampler-boundary-compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-1600:]);result=dict(command=cmd,compile_exit_code=p.returncode,ready=False,scope='NEGATIVE_METADATA_BOUNDARY_NOT_EQUIVALENCE')
if p.returncode==0:
 p=subprocess.run([str(W/'sampler_boundary')],capture_output=True,text=True,timeout=20);(O/'sampler-boundary-run.log').write_text(p.stdout+p.stderr);result['run_exit_code']=p.returncode;result['sanitizer_failure_confirmed']=p.returncode!=0 and 'AddressSanitizer' in p.stderr;print('run',p.returncode,p.stderr[:1500])
(O/'sampler-boundary-result.json').write_text(json.dumps(result,indent=2))
