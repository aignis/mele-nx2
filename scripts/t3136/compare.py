"""python scripts/t3136/compare.py T3103_RUN_DIRECTORY RESULT.json"""
from pathlib import Path
import sys,json,hashlib,subprocess
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3097/collection-resumed/control/6d00ead4a844989a73ea90b9cd00a6d9/cb8c156a33e2eb7a11d9eb2a9db40f32'
h=hashlib.sha256((C/'t8-telemetry.log').read_bytes()).hexdigest();assert h.startswith('4a91280b'),h
out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True);spec=out.with_suffix('.specs.json');spec.write_text(json.dumps(dict(control=dict(run_dir=str(C)),f1=dict(run_dir=str(Path(sys.argv[1])))),indent=2));p=subprocess.run([sys.executable,str(W/'scripts/t3099/analyze.py'),str(spec),str(out)])
print('CONTROL',str(C),'SHA256',h);sys.exit(p.returncode)
