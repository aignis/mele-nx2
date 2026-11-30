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
paths=[Path(x) for x in shlex.split(Path(sys.argv[1]).read_text())]
assert len(paths)==len(expected)==466 and len({x.name for x in paths})==466,'corpus count/duplicates'
for p in paths:
 assert p.is_absolute(),'use absolute corpus paths'
 assert expected.get(p.name)==hashlib.sha256(p.read_bytes()).hexdigest(),'unverified two-core corpus member: '+str(p)
print('T22_TWO_CORE_CORPUS_PASS 466 exact Switch objects')
