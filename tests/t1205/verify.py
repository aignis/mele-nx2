from pathlib import Path
import json,hashlib,re,struct,sys
R=Path(__file__).resolve().parents[2];O=R/'out/t1205';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
c=json.loads((O/'corpus.json').read_text());assert len(c['objects'])==466
for row in c['objects']:
 target=O/'corpus'/row['name'];assert sha(target)==row['source_sha256']
 stripped=re.sub(r'    // PF BEGIN\n.*?    // PF END\n','',target.read_text(),flags=re.S)
 assert hashlib.sha256(stripped.encode()).hexdigest()==row['input_sha256'],row['name']
 assert sha(O/'objects'/Path(row['name']).with_suffix('.o'))==row['object_sha256']
for file in ['qemu-0.log','qemu-1.log','abi-qemu.log','abi-off-qemu.log','sanitizer.log','thor-gate.log','thor-abi.log','thor-abi-off.log']:
 assert 'PASS' in (O/file).read_text(),file
n=json.loads((O/'thor-bench.json').read_text());assert len(n)==24 and len({(x['pair'],x['binary'],x['enabled']) for x in n})==24
for row in n:assert row['iterations']==5000000 and not row['lost']
recipe=json.loads((O/'e2-recipe.json').read_text());assert recipe['useful_coverage']['game_measured'] is False
assert sha(O/'libguest_profiler.a')==recipe['library']['sha256']
assert recipe['corpus']['totals']==c['totals']
assert sha(O/'reference-reassembly.json')==recipe['reassembly_gate']['sha256']
assert recipe['useful_coverage']['samples']>0
if (O/'receipt.json').exists():
 for relative,record in json.loads((O/'receipt.json').read_text())['files'].items():assert sha(O/relative)==record['sha256'],relative
print('PASS 466 effective source roundtrips, object/library hashes, QEMU/Thor/sanitizers/ABI, all 24 native runs, binary sample coverage and explicit limits')
