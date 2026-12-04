import importlib.machinery,importlib.util,json,os
from pathlib import Path
from unittest.mock import patch
repo=Path(__file__).resolve().parents[2];loader=importlib.machinery.SourceFileLoader('ftp3017',str(repo/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
out=Path('out/t3017/wifi-resume-preflight');out.mkdir(parents=True,exist_ok=True)
for i in range(100):m.save_priority_receipt(out,dict(sequence=i))
real=os.replace;attempts=[]
def intermittent(a,b):
 attempts.append(1)
 if len(attempts)<3:raise PermissionError('injected Windows reader lock')
 return real(a,b)
with patch.object(m.os,'replace',side_effect=intermittent):m.save_priority_receipt(out,dict(sequence=100))
assert len(attempts)==3 and json.loads((out/'receipt.json').read_text())['sequence']==100
with patch.object(m.os,'replace',side_effect=PermissionError('persistent lock')):
 try:m.save_priority_receipt(out,dict(sequence=101));raise AssertionError('unexpected success')
 except PermissionError:pass
assert json.loads((out/'receipt.json').read_text())['sequence']==100
prior=Path('out/t3151/xbox-resume');r=json.loads((prior/'receipt.json').read_text());rows=[json.loads(l) for l in (prior/'progress.jsonl').read_text().splitlines()];entries=json.loads(Path(r['manifest']).read_text());owned=m.priority_checkpoint(r,rows,entries)
result=dict(result='PASS',real_atomic_saves=100,transient_lock_recovered_after_attempts=3,persistent_lock_preserves_prior_receipt=True,previous_verified_routes=r['files_verified'],previous_verified_bytes=r['bytes_verified'],previous_routes_including_interrupted_current=len(owned),network_opened=False)
(out/'test.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
