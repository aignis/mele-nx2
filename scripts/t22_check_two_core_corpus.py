#!/usr/bin/env python3
"""Reject a two-core Switch link using an unrepaired or changed guest corpus."""
import hashlib,json,shlex,sys,os
from pathlib import Path
r=Path(__file__).resolve().parents[1]
expected={x['name']:x['sha256'] for x in json.loads((r/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
# Explicit isolated diagnostic overlays retain all other sealed B1 hashes.
if os.environ.get('T701_CORPUS_RECEIPT'):
 receipt=json.loads(Path(os.environ['T701_CORPUS_RECEIPT']).read_text())
 assert set(receipt)=={'code_241.o','code_341.o','code_377.o','code_390.o'}
 for name,item in receipt.items():
  assert expected[name]==item['original_sha256']
  assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256']
  expected[name]=item['sha256']
# T1122 permits precisely one pinned replacement; all other B1/diagnostic
# hashes remain mandatory. This receipt is emitted by the production build.
if os.environ.get('T1122_CORPUS_RECEIPT'):
 receipt=json.loads(Path(os.environ['T1122_CORPUS_RECEIPT']).read_text())
 assert set(receipt)=={'code_125.o'}
 item=receipt['code_125.o'];assert expected['code_125.o']==item['original_sha256']
 assert hashlib.sha256(Path(item['path']).read_bytes()).hexdigest()==item['sha256']
 expected['code_125.o']=item['sha256']
# T1214 replaces the entire corpus only through the sealed corrected utility manifest.
if os.environ.get('T1214_CORPUS_MANIFEST'):
 manifest_path=Path(os.environ['T1214_CORPUS_MANIFEST'])
 assert hashlib.sha256(manifest_path.read_bytes()).hexdigest()=='9158d3e91555d346e53ab61b9348340ff5bfea49b52d0d458ee2e878f731f8a7'
 rows=json.loads(manifest_path.read_text())
 assert len(rows)==466 and {x['name'] for x in rows}==set(expected)
 expected={x['name']:x['sha256'] for x in rows}
# T1503 pins the single accepted regenerated function object over the sealed corpus.
if os.environ.get('T1503_CORPUS_RECEIPT'):
 receipt=json.loads(Path(os.environ['T1503_CORPUS_RECEIPT']).read_text())
 assert receipt['ready'] is True and receipt['commit']=='5faab927c46e01b20eb43d0d16452fcb90b3f0e7'
 assert receipt['optional_changes_included'] is False and receipt['global_dispatch_changed'] is False and receipt['runtime_changed'] is False
 assert receipt['qemu']['status']=='PASS' and receipt['qemu']['cases']==32
 assert len(receipt['replacements'])==1
 item=receipt['replacements'][0];assert item['path']=='objects/code_111.o' and expected['code_111.o']==item['reference_sha256']
 object_path=Path(os.environ['T1503_CORPUS_RECEIPT']).parent/item['path']
 assert hashlib.sha256(object_path.read_bytes()).hexdigest()==item['sha256']
 expected['code_111.o']=item['sha256']
# T1516 permits only the accepted code_008 delta over the exact126 corpus.
if os.environ.get('T1516_CORPUS_RECEIPT'):
 rp=Path(os.environ['T1516_CORPUS_RECEIPT']);receipt=json.loads(rp.read_text())
 assert receipt['ready'] is True and receipt['commit']=='dbf62b5c2a9492767030f44247607f5a8c5bcb3a'
 assert receipt['reference_nro']['sha256']=='4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180'
 assert receipt['runtime_changed'] is False and receipt['global_dispatch_changed'] is False
 assert receipt['qemu']['status']=='PASS' and receipt['qemu']['cases']==64 and not receipt['qemu']['failures']
 assert expected['code_111.o']=='9f8de0b859a5d78015cdd623e89717ae9c331e6796de45d909bfaa86b43a5a08'
 assert len(receipt['replacements'])==1
 item=receipt['replacements'][0]
 assert item['path']=='objects/code_008.o' and expected['code_008.o']==item['reference_sha256']
 assert item['sha256']=='6aea01cab1b75f1c43e7f4d02921c64e4c61c7c603b87498303271fc40e575bc'
 assert hashlib.sha256((rp.parent/item['path']).read_bytes()).hexdigest()==item['sha256']
 expected['code_008.o']=item['sha256']
# T1552 accepts the sealed PARTIAL overlay only over the effective 127 corpus.
if os.environ.get('T1552_CORPUS_RECEIPT'):
 rp=Path(os.environ['T1552_CORPUS_RECEIPT']); receipt=json.loads(rp.read_text())
 assert receipt['ready'] is True and receipt['commit']=='22c9557f1713b7a3ce89f129bf1712f157905ace'
 assert receipt['soft_flags'] is False and receipt['clean'] is False
 binding=json.loads((rp.parent/'composition-binding.json').read_text())
 assert binding['base_commit']=='5ce95f6db23c1c0180348f743682a760ce8244b1'
 assert binding['runtime_commit']=='7c9b52fe264d35cfae5b21ac243efbd658336d56'
 assert len(binding['corpus'])==466 and {x['name'] for x in binding['corpus']}==set(expected)
 for item in binding['corpus']:
  assert expected[item['name']]==item['reference_sha256']
  assert item['off_equivalent'] is True and item['outside_hooks_exact'] is True
  assert hashlib.sha256((rp.parent/item['package_object']).read_bytes()).hexdigest()==item['object_sha256']
  expected[item['name']]=item['object_sha256']
# T1554 accepts the sealed PARTIAL overlay only over the effective 127 corpus.
if os.environ.get('T1554_CORPUS_RECEIPT'):
 rp=Path(os.environ['T1554_CORPUS_RECEIPT']); receipt=json.loads(rp.read_text())
 assert receipt['ready'] is True and receipt['commit']=='e1cf9df15351bdfae0226fd21a4f181cb995d874'
 assert receipt['soft_flags'] is False and receipt['clean'] is False
 binding=json.loads((rp.parent/'composition-binding.json').read_text())
 assert binding['base_commit']=='5ce95f6db23c1c0180348f743682a760ce8244b1'
 assert binding['runtime_base_commit']=='7c9b52fe264d35cfae5b21ac243efbd658336d56'
 assert len(binding['corpus'])==466 and {x['name'] for x in binding['corpus']}==set(expected)
 for item in binding['corpus']:
  assert expected[item['name']]==item['reference_sha256']
  assert item['off_equivalent'] is True and item['outside_hooks_exact'] is True
  assert hashlib.sha256((rp.parent/item['package_object']).read_bytes()).hexdigest()==item['object_sha256']
  expected[item['name']]=item['object_sha256']
paths=[Path(x) for x in shlex.split(Path(sys.argv[1]).read_text())]
assert len(paths)==len(expected)==466 and len({x.name for x in paths})==466,'corpus count/duplicates'
for p in paths:
 assert p.is_absolute(),'use absolute corpus paths'
 assert expected.get(p.name)==hashlib.sha256(p.read_bytes()).hexdigest(),'unverified two-core corpus member: '+str(p)
print('T22_TWO_CORE_CORPUS_PASS 466 exact Switch objects')
