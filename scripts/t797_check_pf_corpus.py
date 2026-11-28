#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,shlex,sys
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
e=Path('/home/icasula/e1-t796-pf/out/t796');d=json.loads((e/'delivery.json').read_text())
assert d['base']=='3e9e0ba68012b6058c02e7ce074ce2d8174004e4' and d['commit']=='d314d045084c2b6d12fc7794ffeb84abdf080636'
for n,h in d['evidence'].items():
 matches=[p for p in e.rglob(n) if sha(p)==h];assert len(matches)==1,(n,matches)
assert sha(e/'switch-corpus.rsp')==d['rsp_sha256']
objects=json.loads((e/'objects.json').read_text());retained=json.loads((e/'retained-inputs.json').read_text())
expected={x['candidate']:x['candidate_sha256'] for x in objects}
expected.update({x['path']:x['sha256'] for x in retained})
paths=shlex.split(Path(sys.argv[1]).read_text())
assert len(paths)==len(expected)==466 and len(objects)==460 and len(retained)==6
assert paths==shlex.split((e/'switch-corpus.rsp').read_text())
for p in paths:assert sha(Path(p))==expected[p],p
for x in objects:assert sha(Path(x['original_object']))==x['original_sha256']
print('T797_PF_CORPUS_PASS 460 PF +6 retained; permanent inputs unchanged')
