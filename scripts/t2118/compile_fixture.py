"""Compile the real-pass fixture for Switch; this is not execution or a host-link retry."""
from pathlib import Path
import subprocess,json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract');W=Path('/tmp/me1-build/t2118');c=json.loads((O/'compile-results.json').read_text())[0]['command'];c[c.index('-c')+1]=str(O/'pipeline_cases.cpp');c[c.index('-o')+1]=str(W/'pipeline_cases.o')
p=subprocess.run(c,capture_output=True,text=True);(O/'pipeline-fixture-compile.log').write_text(p.stdout+p.stderr);print('compile',p.returncode,(p.stdout+p.stderr)[-1800:]);result=dict(command=c,compile_exit_code=p.returncode,execution='NOT_RUN',ready=False)
if p.returncode==0: result['object_sha256']=hashlib.sha256((W/'pipeline_cases.o').read_bytes()).hexdigest()
(O/'pipeline-fixture.json').write_text(json.dumps(result,indent=2))
