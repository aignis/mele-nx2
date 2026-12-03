"""Build from existing T2395 lowerings, without Thor access."""
import hashlib,json,subprocess,shutil
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2401');P=O/'arm-package'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 P.mkdir(parents=True,exist_ok=True);rows=[]
 prior=json.loads((O.parent/'t2395-ring-stress/build.json').read_text())
 for row in prior['builds']:
  mode=row['mode'];old=Path('/tmp/me1-build/t2395')
  inputs=[old/(mode+'.S'),old/'guest_context.S',old/'guest_context_abi.h']
  for p in inputs:assert sha(p)==row['sources_before_after'][str(p)]
  sources=[W/'scripts/t2401/stress.c',W/'scripts/t2401/witness.h',*sorted((W/'runtime/switch/source').glob('*.h')),*inputs]
  before={str(p):sha(p) for p in sources}
  cmd=['aarch64-linux-gnu-gcc','-static','-O2','-pthread','-march=armv8.4-a','-I'+str(W/'runtime/switch/source'),'-I'+str(old),str(W/'scripts/t2401/stress.c'),str(inputs[0]),str(inputs[1]),'-o',str(P/mode)]
  subprocess.run(cmd,check=True,capture_output=True)
  assert all(sha(p)==v for p,v in before.items())
  rows.append(dict(mode=mode,command=cmd,inputs=before,binary_sha256=sha(P/mode)))
 (O/'build.json').write_text(json.dumps(dict(task='T2401',builds=rows),indent=2)+'\n')
if __name__=='__main__':main()
