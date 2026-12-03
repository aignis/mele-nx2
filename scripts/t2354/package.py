"""Freeze relaxed corpus delivery for 4.2; no Thor launch or SD operation."""
from pathlib import Path
import hashlib,json,sys,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2354-f41'
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compute_receipt_digest
sys.path.insert(0,str(W/'scripts'));from cpu_abi import ABI_ID,tags
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
g=read(O/'generation.json');sw=read(O/'corpus-receipt.json');th=read(O/'thor-corpus-receipt.json')
assert g['generator_commit']=='f16cea2429738dcdc204a7b12e4a70030491676d' and g['returncode']==0 and g['tso'] is False
assert read(O/'qemu64.json')['status']=='PASS_FRESH_QEMU64'
assert sw['object_count']==th['object_count']==466
expected=set(read(W/'metadata/tasks/T2214/recipe.json')['expected_members'])
targets={}
for target,rows in [('switch',sw['rows']),('thor',th['rows'])]:
 assert {x['name'] for x in rows}==expected
 members=[];support=[]
 for row in rows+[x for x in th['support'] if x['target']==target]:
  cr=Path(row['compile_receipt']);rec=read(cr);obj=Path(row['object']);src=Path(row.get('equivalent_new_source',row.get('source',O/'dispatch/dispatch_gen.c')))
  assert sha(obj)==row['object_sha256']==rec['object']['sha256'] and sha(cr)==row['compile_receipt_sha256']
  assert rec['compile_returncode']==0 and rec['receipt_digest_sha256']==compute_receipt_digest(rec) and tags(obj)==[ABI_ID]
  assert rec['sources'][0]['sha256_before']==rec['sources'][0]['sha256_after']==sha(src)
  if target=='switch' and row not in rows:assert '-mtp=soft' in rec['command']
  item=dict(member=row['name'],path=str(obj),sha256=sha(obj),source=str(src),source_sha256=sha(src),compiler_receipt=str(cr),compiler_receipt_sha256=sha(cr),compiler_receipt_digest_sha256=rec['receipt_digest_sha256'],preserved=bool(row.get('preserved_by_exact_source_and_object_hash')))
  (members if row in rows else support).append(item)
 assert len(support)==1
 targets[target]=dict(objects=members,support=support,object_count=466,preserved=sum(x['preserved'] for x in members),recompiled=sum(not x['preserved'] for x in members))
# Atomic and fence instructions must remain identical in order for each chunk.
atomic=re.compile(r'^\s*(?:ldaxr|ldxr|stlxr|stxr|ldaxp|ldxp|stlxp|stxp|cas|swp|ldadd|ldclr|ldeor|ldset|ldsmax|ldsmin|ldumax|ldumin|stadd|stclr|steor|stset|stsmax|stsmin|stumax|stumin)')
def protected_sequence(text):
 out=[];explicit_fence=False
 for line in text.splitlines():
  guest=re.match(r'\s*// 0x[0-9a-f]+: (.*)',line)
  if guest:explicit_fence=bool(re.match(r'(?:MFENCE|LFENCE|SFENCE)\b',guest[1]))
  if atomic.match(line) or (explicit_fence and re.match(r'\s*(?:dmb|dsb|isb)\b',line)):out.append(line.strip())
 return out
rows=[]
for src in sorted((O/'sources').glob('*.s')):
 old=R/'out/t2328-af-variant/sources'/src.name
 a=protected_sequence(old.read_text());b=protected_sequence(src.read_text())
 assert a==b,src.name
 rows.append(dict(member=src.stem+'.o',atomic_and_explicit_fence_instructions=len(b),sequence_sha256=hashlib.sha256(('\n'.join(b)+'\n').encode()).hexdigest()))
assert len(rows)==466
save(O/'atomic-fence-identity.json',dict(status='PASS_STATIC_ATOMIC_EXPLICIT_FENCE_SEQUENCE',ordinary_TSO_DMB='May change; counted separately; not explicit guest fences',rows=rows,limit='Static emitted atomics/fences only; atomics crossing16-byte boundaries not accredited; no concurrency proof'))
for name,corpus in [('relaxed',O/'sources'),('AF-control',R/'out/t2328-af-variant/sources')]:
 subprocess.run(['python3',str(W/'scripts/t2354/count_accesses.py'),'--corpus',str(corpus),'--output',str(O/(name+'-access-counts.json'))],check=True)
manifest=dict(schema=1,task='T2354',status='CORPUS41_QEMU_READY_FOR42_NOT_RUN',generation_id=sha(O/'generation.json'),generator_commit=g['generator_commit'],tso=False,owner='E2 only',targets=targets,dispatch_entries=th['dispatch_entries'],control_NRO_sha256=g['control_NRO_sha256'],runtime_renderer='Unchanged; no F4 runtime selected until 4.2 receipt',QEMU='PASS fresh corpus64-case plus reused T2348 single-thread98-case bank',evidence={n:sha(O/n) for n in ['generation.json','generator-sources.json','transforms.json','dispatch-generation.json','qemu64.json','atomic-fence-identity.json','relaxed-access-counts.json','AF-control-access-counts.json']},limits=['Atomics crossing16-byte boundaries not accredited','Directed QEMU is not whole-game or concurrency equivalence','No relaxed Thor before4.2; no SD','Publication pending; no authentication retry','No optimization accepted before stress and THOR-2 vs F3-AF'])
save(O/'delivery-manifest.json',manifest)
print('CORPUS41_READY_FOR42', {k:(v['recompiled'],v['preserved']) for k,v in targets.items()})
