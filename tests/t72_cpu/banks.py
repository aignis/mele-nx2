"""Run existing corrected80 CPU regressions on the isolated72 source tree."""
from pathlib import Path
import subprocess,json,sys
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu/banks';o.mkdir(parents=True,exist_ok=True)
commands=[['tests/t80/run_context.py'],['tests/t80/run_boundaries.py'],['tests/t80/qemu.py'],['tests/t80/indirect.py','--out','out/t72_cpu/banks/indirect'],['tests/t80/run_hle.py','out/t72_cpu/banks/hle','/home/icasula/e2-t72-all-in-one/out/codex-imports/final'],['tests/t80/run_hle.py','out/t72_cpu/banks/hle-threaded','/home/icasula/e2-t72-all-in-one/out/codex-imports/final','--threaded'],['tests/t808/run.py','out/t72_cpu/banks/hle76'],['tests/t832/parser.py'],['tests/t832/selector_test.py'],['tests/t837/test.py'],['tests/t837/litmus.py'],['scripts/test_check_nro.py']]
results=[]
for i,args in enumerate(commands):
 cmd=[sys.executable,*args]
 with (o/f'{i}.log').open('w') as log:x=subprocess.run(cmd,cwd=r,stdout=log,stderr=subprocess.STDOUT)
 results.append(dict(command=cmd,returncode=x.returncode,log=str(o/f'{i}.log')))
 (o/'results.json').write_text(json.dumps(results,indent=2))
 assert x.returncode==0,str(o/f'{i}.log')
 print(i,'PASS',flush=True)
