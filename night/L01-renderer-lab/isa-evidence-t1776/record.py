"""Record T1778 invocation identities after the unchanged T1776 gate succeeds."""
import hashlib,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/L01-renderer-lab')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=R/'isa.json';v=R/'verification.json';s=R/'isa-evidence-t1776/final.py'
assert sha(v)=='08f940f95744a3535a3af19b25a82176469f088fd8f521618e969d3e133c9721'
assert sha(s)=='a10aaef5cf75dea41f140d8bc0b2bd2c12a654a5a5a5bd91eb0d7a2c8b864306'
x=json.loads(p.read_text());assert x['status']=='PASS_ISA_ONLY' and x['verification_sha256']==sha(v)
x.update(task='T1778',requested_script_sha256=sha(s),executed_script_sha256=sha(Path(__file__).with_name('final.py')),parser_correction='Overlay provider is relative lift_overlay.o in map; original execution stopped at that assertion; cached scans retained with input and output SHA256')
i=json.loads(v.read_text())['integration_reference'];x['integration_reference_as_reported']=i
x['limits'].append('Producer verification declares integration commit '+i['commit']+' but remote '+i['remote']+'; remote identity gate is not accredited by this ISA audit')
p.write_text(json.dumps(x,indent=2)+'\n')
print('T1778 ISA receipt annotated')
