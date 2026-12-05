from pathlib import Path
import hashlib,json,sys
D=Path(__file__).parent; O=Path(sys.argv[1]);r=json.loads((D/'recipe.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(D/'memory-budget.patch')==r['patch_sha256']
assert sha(O/'libhos_cpu.so')==r['library_sha256']
assert sha(O/'build-receipt.json')==r['receipt_sha256']
b=json.loads((O/'build-receipt.json').read_text())
for cmd in b['commands']:
 assert cmd['returncode']==0 and sha(O/(cmd['name']+'.log'))==cmd['log_sha256']
for name in ['svc-default','svc-bank']:assert '21 tests, 0 failed' in (O/(name+'.log')).read_text()
assert 'PASS arena=0xe0000000' in (O/'budget-sufficient.log').read_text()
assert 'PASS six CPU linked dispatcher' in (O/'budget-sufficient.log').read_text()
for p,h in r['affinity_source_sha256'].items():assert b['source_blob_sha256'][p]==h
print('PASS patch, library, source identities and all directed/21-case suite logs')
