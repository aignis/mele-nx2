"""Run the frozen-generator differential cases through the accredited bank driver."""
from pathlib import Path
import subprocess,hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2328-af-variant')
c='4d020f2b81ac7becd9d7a42bf943d72ae5ed6594'
source=subprocess.check_output(['git','-C',str(W),'show',c+':scripts/t2326/bank.py'])
output=source.replace(b'out/t2326-af',b'out/t2328-af-variant').replace(b'/tmp/me1-build/t2326-bank',b'/tmp/me1-build/t2328-bank')
(O/'bank.py').write_bytes(output)
(O/'bank-transformation.json').write_text(json.dumps(dict(commit=c,git_path='scripts/t2326/bank.py',blob_sha256=hashlib.sha256(source).hexdigest(),output_sha256=hashlib.sha256(output).hexdigest(),transformation='Only isolated output and temporary directory names; semantic fixture driver unchanged'),indent=2)+'\n')
subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/me1-sw2/out/t2328-af-variant/bank.py'],check=True)
(O/'af-bank.json').write_bytes((O/'result.json').read_bytes())
