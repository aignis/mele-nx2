"""Verify object-only audit evidence before delivering deferred final-binding receipt."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2399-fp-isa')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
d=json.loads((O/'verification.json').read_text());assert d['status']=='PASS_INCREMENTAL_OBJECTS_ONLY_FINAL_BINDING_PENDING' and len(d['changed_objects'])==93
assert sha(O/'preserved.json')==d['preserved_ledger_sha256']
for row in d['changed_objects']:
 assert sha(win(row['path']))==row['sha256'];assert sha(win(row['audit_result']))==row['audit_result_sha256'];assert not row['raw_forbidden_hits']
 a=json.loads(win(row['audit_result']).read_text());assert not a['prohibited'] and not a['observed_sme_sve']
for row in json.loads((O/'preserved.json').read_text()):assert sha(win(row['path']))==row['sha256']==sha(win(row['inherited_from']))
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip();tools={}
for p in Path(__file__).parent.glob('*.py'):
 blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+p.relative_to(W).as_posix()]);assert blob==p.read_bytes().replace(b'\r\n',b'\n');tools[p.name]=hashlib.sha256(blob).hexdigest()
r=dict(task='T2399',status=d['status'],recipe_commit=commit,recipes_blob_sha256=tools,evidence='out/t2399-fp-isa',verification_sha256=sha(O/'verification.json'),baseline_ISA_sha256=d['baseline_ISA_sha256'],auditor_sha256=d['auditor_sha256'],changed_objects=93,preserved_corpus_objects=373,decoded_words=d['decoded_words'],raw_executable_words=d['raw_executable_words'],relocations=d['relocations'],pending=d['pending'],limits=d['limits'],space_free_bytes={x:shutil.disk_usage(x+':/').free for x in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/t2399/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,indent=2)+'\n');print('PASS object-only receipt:',r['decoded_words'],'decoded words;',r['relocations'],'relocations; final ELF/NRO pending')
