from pathlib import Path
import subprocess,hashlib,json,time
p=Path('V:/masseffect/me1-sw2/out/e2-fastclear/cmake-target'); exe=Path('V:/masseffect/me1-sw2/out/e3-fastclear-cmake/build/e2_fastclear_visual.exe')
result={'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'timeout_seconds':120}
try:
 with (p/'mapping-run.stdout.log').open('wb') as out, (p/'mapping-run.stderr.log').open('wb') as err:
  completed=subprocess.run([str(exe)],stdout=out,stderr=err,timeout=120,cwd=str(p))
 result['exit']=completed.returncode; result['status']='FAIL' if completed.returncode else 'PASS'
except subprocess.TimeoutExpired:
 result['status']='FAIL timeout'; result['exit']=None
(p/'mapping-run-result.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result))
