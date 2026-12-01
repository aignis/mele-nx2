from pathlib import Path
import hashlib,json,subprocess,datetime
O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/N02-indirect-counter');T=Path('/tmp/me1-build/t1763-N02')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((O/'compile-receipt.json').read_text());sel=json.loads((O/'selected-object.json').read_text())[0]
assert sha(T/'dispatch_gen.o')==sel['after']['sha256']==receipt['object']['sha256']
v=json.loads((O/'verification.json').read_text());v['checks']['selected_object_matches_compile_receipt']='PASS';v['checks']['linked_runtime_66_preserved_in_tmp']=str(T);v['integration_reference']['remote_at_delivery']=subprocess.check_output(['git','-C','/home/icasula/e1-spin-fastpath/src','ls-remote','origin','refs/heads/integration/me1'],text=True).strip()
(O/'verification.json').write_text(json.dumps(v,indent=2))
print('Selected object receipt binding PASS')
