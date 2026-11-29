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
paths=[Path(x) for x in shlex.split(Path(sys.argv[1]).read_text())]
assert len(paths)==len(expected)==466 and len({x.name for x in paths})==466,'corpus count/duplicates'
for p in paths:
 assert p.is_absolute(),'use absolute corpus paths'
 assert expected.get(p.name)==hashlib.sha256(p.read_bytes()).hexdigest(),'unverified two-core corpus member: '+str(p)
print('T22_TWO_CORE_CORPUS_PASS 466 exact Switch objects')
