"""Run the package validation against the immutable compiled source snapshot."""
from pathlib import Path
import subprocess,os,sys,hashlib,json
here=Path(__file__).resolve().parent;out=Path('/mnt/v/masseffect/me1-sw2/out/t1987-hle-routing')
os.environ['T1987_SOURCE_ROOT']='/tmp/me1-build/t1987/source-a54fdeec'
inputs=list(here.glob('*.py'))+list(here.glob('*fixture.c'));before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
for name in ['test','savedata','supplemental','verify']:
 p=subprocess.run([sys.executable,str(here/(name+'.py'))],capture_output=True,text=True,timeout=420)
 (out/('validation-'+name+'.log')).write_text(p.stdout+p.stderr)
 print(name,p.returncode,flush=True)
 if p.returncode:print((p.stdout+p.stderr)[-2500:]);sys.exit(p.returncode)
assert before=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
(out/'validation-inputs.json').write_text(json.dumps(before,indent=2)+'\n')
print('PASS frozen input validation complete')
