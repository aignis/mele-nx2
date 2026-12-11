"""Seal exact source delta, compiled object, directed bank and incremental ISA."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2423-audio-order');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def win(p):return Path(p.replace('/mnt/v/','V:/'))
d=read(O/'delta.json');r=read(O/'replacement-recipe.json');v=read(O/'verification.json');a=read(O/'isa.json');row=r['rows'][0]
assert len(d['sites'])==11 and len(set(x['pc'] for x in d['sites']))==11
text=win(d['source']['path']).read_bytes().decode();ref=win(d['reference']['path']).read_bytes().decode()
for x in d['sites']:
 assert text.count(x['after'])==1 and x['after'] in ref
 text=text.replace(x['after'],x['before'],1)
assert text.encode()==win(d['baseline']['path']).read_bytes()
for k in ['source','object','compile_receipt']:assert sha(win(row[k]))==row[k+'_sha256']
assert sha(O/'replacement-recipe.json')==v['replacement_recipe_sha256']==a['replacement_recipe_sha256']
assert a['sha256']==row['object_sha256'] and not a['raw_forbidden_hits']
assert sha(win(a['audit_result']))==a['audit_result_sha256']
bank=read(O/'bank.json');assert bank['status']=='PASS' and bank['results'][0]['stdout']==bank['results'][1]['stdout']
for n,h in bank['sources'].items():assert sha(O/n)==h
corpus=read(O/'candidate-corpus.json')['rows'];assert len(corpus)==466
for x in corpus:assert sha(win(x['object']))==x['object_sha256']
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();tools={}
for p in Path(__file__).parent.glob('*.py'):
 blob=subprocess.check_output(['git','show',commit+':'+p.relative_to(W).as_posix()]);assert blob==p.read_bytes().replace(b'\r\n',b'\n');tools[p.name]=hashlib.sha256(blob).hexdigest()
receipt=dict(task='T2423',status='PASS_EXACT_DELTA_BANK_COMPILED_OBJECT_INCREMENTAL_ISA',recipe_commit=commit,recipes_blob_sha256=tools,evidence='out/t2423-audio-order',pcs=r['pcs'],source_sha256=row['source_sha256'],object_sha256=row['object_sha256'],compile_receipt_sha256=row['compile_receipt_sha256'],replacement_recipe_sha256=sha(O/'replacement-recipe.json'),bank_sha256=sha(O/'bank.json'),isa_sha256=sha(O/'isa.json'),decoded_words=a['decoded_words'],relocations=a['relocation_count'],bank=bank['results'][0]['stdout'].strip(),other_corpus_objects_preserved=465,limits=bank['scope'],pending=a['limits'],space_free_bytes={x:shutil.disk_usage(x+':/').free for x in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/tasks/T2423/verification.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
