"""Seal T874 replacements, preserving original corpus and prior evidence."""
from pathlib import Path
import sys,json,hashlib,subprocess,shlex
r=Path(__file__).resolve().parents[2];o=r/'out/t874';sys.path.insert(0,str(r/'scripts'))
from cpu_abi import require as abi
from runtime_recipe import check
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior_path=r/'out/recipe-tests/delivery.json';prior=json.loads(prior_path.read_text());rows=json.loads((o/'final/runtime.json').read_text())['objects']
manifest=json.loads(Path(prior['corpus_manifest']).read_text())
if 'synth_manifest' in prior:manifest+=json.loads(Path(prior['synth_manifest']).read_text())
paths=shlex.split(Path(prior['corpus_rsp']).read_text());assert len(paths)==len(manifest)==466
assert sha(prior['corpus_rsp'])==prior['corpus_rsp_sha256']
for row in manifest:assert sha(row['candidate'])==row['sha256']
abi(paths+[row['object'] for row in rows])
for row in rows:
 a=o/'final/compiler-audit'/(row['name']+'.json');j=json.loads(a.read_text());assert j['sha256']==sha(row['object'])==row['sha256']
 row['command']=j['command'];row['compiler_audit']=str(a);row['compiler_audit_sha256']=sha(a);row['effective_macros']=str(a.with_suffix('.macros'));row['effective_macros_sha256']=sha(a.with_suffix('.macros'))
 row['source_hashes']={p:sha(p) for p in Path(row['depfile']).read_text().replace('\\\n',' ').split() if p.startswith(str(r)+'/') and Path(p).is_file()}
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip();branch=subprocess.check_output(['git','-C',str(r),'branch','--show-current'],text=True).strip()
changed=subprocess.check_output(['git','-C',str(r),'diff',prior['commit'],'--name-only'],text=True).splitlines()
assert all(p in ['runtime/switch/Makefile.runtime-lift','tests/'+('t823' if prior['candidate']=='77b' else 't80')+'/runtime.py'] or p.startswith('tests/t874/') for p in changed),changed
assert json.loads((o/'analysis.json').read_text())['exact_instruction_bytes_equal70']
d={**prior,'task':'T874','commit':head,'branch':branch,'supersedes_commit':prior['commit'],'runtime_replacements':rows,'previous_delivery':str(prior_path),'previous_delivery_sha256':sha(prior_path),'evidence':{str(p):sha(p) for p in o.rglob('*') if p.is_file() and p.suffix in ('.json','.dis','.txt','.log') and p.name!='delivery.json'},'integration':'Preserve exact77/80 base, corpus and all other objects/libraries. Replace all13/15 objects from this T874 receipt, superseding previous77b/80b set. Dispatcher specifically has no LIFT_NOLOG, ring1, HOST_IMPORT_BUFFERS1, FAST_HLE0; other native flags preserved. Do not alter checkers. No NRO/FTP/physical validation in T874.','commands':{'build':['python3',str(r/'tests'/('t823' if prior['candidate']=='77b' else 't80')/'runtime.py')],'verify':['python3',str(r/'tests/t874/verify.py')],'seal':['python3',str(r/'tests/t874/seal.py')]},'sources':{p:sha(r/p) for p in changed},'configuration':{**prior['configuration'],'dispatcher':{'LIFT_NOLOG':'undefined','LIFT_TRACE_RING':1,'ME1_HOST_IMPORT_BUFFERS':1,'ME1_FAST_HLE':0}}}
(o/'delivery.json').write_text(json.dumps(d,indent=2)+'\n');assert check(o/'delivery.json')==len(rows)
print('T874_SEALED',d['candidate'],len(rows),'ABI3 objects,466 original corpus hashes verified',o/'delivery.json')
