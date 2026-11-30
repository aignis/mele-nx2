from pathlib import Path
import json,hashlib,sys
p=Path(sys.argv[1]).resolve();j=json.loads((p/'receipt.json').read_text());sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
for n,v in j['artifacts'].items():
 f=p/n;assert f.resolve().is_relative_to(p);assert f.stat().st_size==v['bytes'] and sha(f)==v['sha256'],n
assert j['parent'].startswith('68e615f4');assert j['selector_cases']==121;assert j['local_audit']['machine_code_and_relocations_identical'];assert j['regression_tests']==46
b=json.loads((p/'switch-build.json').read_text());assert b['exact_production_core']
for f in (p/'switch').iterdir():assert sha(f)==b['artifacts']['switch/'+f.name]
print('PASS',j['commit'],len(j['artifacts']),'artifacts;equivalent optional experiment;no local gain')
