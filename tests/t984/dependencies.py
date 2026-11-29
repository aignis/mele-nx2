from pathlib import Path
import subprocess,json
R=Path(__file__).resolve().parents[2];O=R/'out/t984';B=O/'tests-candidate';ref=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/project')
cmd=json.loads((B/'receipt.json').read_text())['commands'][0]
cmd=[str(R/'tests/t984/dependencies.c') if x.endswith('/tests/t981/conditions.c') else str(O/'dependencies') if x==str(B/'conditions') else x for x in cmd]
subprocess.run(cmd,check=True)
for i in range(3):
 v=subprocess.run([str(O/'dependencies')],capture_output=True,text=True,timeout=12);(O/('dependencies-'+str(i)+'.log')).write_text(v.stdout+v.stderr);assert v.returncode==0,v.stdout+v.stderr
print('PASS: shared mutex dependencies + middle unlink + destroy/reuse, three executions')
