"""Verify every hash-keyed receipt and seal object-only evidence."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2422-f4-object-isa')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def win(p):return Path(p.replace('/mnt/v/','V:/'))
d=read(O/'verification.json');assert d['task']=='T2422'
assert sha(O/'effective-inputs.json')==d['effective_inventory_sha256']
assert sha(O/'preserved.json')==d['preserved_ledger_sha256']
for row in d['audited_objects']:
 assert sha(win(row['path']))==row['sha256']
 assert sha(win(row['audit_result']))==row['audit_result_sha256']
 assert sha(Path(__file__).with_name('elf.py'))==row['inspector_sha256']
 assert row['auditor_sha256']=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
 a=read(win(row['audit_result']));assert not a['prohibited'] and not a['observed_sme_sve'] and not row['raw_forbidden_hits']
 assert read(O/(row['sha256']+'.coverage.json'))==row
 ref=row['reference_comparison']
 if ref:assert sha(win(ref['reference_path']))==ref['reference_sha256']
# Linux-only archive paths are checked by audit.py before and after the audit.
for row in read(O/'preserved.json'):
 if row['path'].startswith('/mnt/v/'):assert sha(win(row['path']))==row['sha256']
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
tools={}
for p in Path(__file__).parent.glob('*.py'):
 blob=subprocess.check_output(['git','-C',str(W),'show',commit+':'+p.relative_to(W).as_posix()]);assert blob==p.read_bytes().replace(b'\r\n',b'\n');tools[p.name]=hashlib.sha256(blob).hexdigest()
r=dict(task='T2422',status=d['status'],recipe_commit=commit,recipes_blob_sha256=tools,evidence='out/t2422-f4-object-isa',verification_sha256=sha(O/'verification.json'),total_inputs=d['total_inputs'],audited_objects=len(d['audited_objects']),preserved_inputs=d['preserved_inputs'],decoded_words=d['decoded_words'],relocations=d['relocations'],gaps=d['gaps'],pending=d['pending'],limits=d['limits'],space_free_bytes={x:shutil.disk_usage(x+':/').free for x in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/tasks/T2422/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
