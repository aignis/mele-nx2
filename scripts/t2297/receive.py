"""Receive actual T2273 delivery; no build, launch or NRO link."""
from pathlib import Path
import sys,json,hashlib,importlib.util,functools,shlex
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2297-f3-reception';P=R/'out/t2273-jump-metadata';O.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts'));from cpu_abi import tags,ABI_ID
spec=importlib.util.spec_from_file_location('receive2214',W/'scripts/t2214/receive.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
@functools.lru_cache(None)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
base.sha=sha
m=json.loads((P/'delivery-manifest.json').read_text());recipe=json.loads((W/'metadata/tasks/T2214/recipe.json').read_text());assert m['generator']['commit']=='42b08eee31bc14a1cd2df8155d0d7e81ca4c4423';result=base.validate(m,recipe)
assert len(m['targets']['switch']['objects'])==len(m['targets']['thor']['objects'])==466
counts={};bindings={}
for target in ['switch','thor']:
 fresh=preserved=0
 for row in m['targets'][target]['objects']+m['targets'][target]['support']:
  env=json.loads(Path(row['receipt']).read_text());rp=env['compiler_receipt'];assert sha(rp)==env['compiler_receipt_sha256'];raw=json.loads(Path(rp).read_text());copy=dict(raw);digest=copy.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(copy,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==digest==env['compiler_receipt_digest_sha256']
  assert raw['compile_returncode']==0 and raw['object']['sha256']==row['sha256']
  assert raw['sources'] and raw['sources'][0]['sha256_before']==raw['sources'][0]['sha256_after']==env['source_sha256'];assert sha(raw['sources'][0]['local_path'])==env['source_sha256']
  assert tags(row['path'])==[ABI_ID],row['member']
  if row in m['targets'][target]['objects']:
   if True:
    isnew='/out/t2273-jump-metadata/' in rp
    fresh+=int(isnew);preserved+=int(not isnew)
   bindings[row['member']]=env['source_sha256']
 counts[target]=dict(objects=466,support=len(m['targets'][target]['support']),new_compile_receipts=fresh,preserved_equivalent=preserved)
 print('PASS_TARGET',target,counts[target],flush=True)
assert counts['switch']['new_compile_receipts']==270 and counts['switch']['preserved_equivalent']==196
cr=json.loads((P/'corpus-receipt.json').read_text());assert len(cr['rows'])==466
for x in cr['rows']:
 assert sha(x['source'])==x['source_sha256'];assert sha(x['object'])==x['object_sha256'];assert sha(x['compile_receipt'])==x['compile_receipt_sha256']
 if '/out/t2273-jump-metadata/' not in x['compile_receipt']:
  assert x['preserved_by_exact_source_and_object_hash'] is True
  assert sha(x['equivalent_new_source'])==x['equivalent_new_source_sha256']==x['source_sha256']
assert sha(m['fresh_Thor_ELF']['path'])==m['fresh_Thor_ELF']['sha256']
for target,d in result.items():(O/(target+'-corpus.rsp')).write_text('\n'.join(shlex.quote(x) for x in d['objects'])+'\n')
v=dict(task='T2297',status='PASS_INPUT_RECEPTION_ONLY_NORMANDY_PENDING',source_delivery='013c9cc9ee2e62457134c40fdc5221ad0af16a0b',manifest_path='out/t2273-jump-metadata/delivery-manifest.json',manifest_sha256=sha(P/'delivery-manifest.json'),generation_id=m['generation_id'],generator=m['generator'],transformations=[{k:t[k] for k in ['path','commit','sha256','configuration']} for t in m['transformations']],profiler=False,parity=True,targets=counts,CPU_ABI=ABI_ID.decode(),preserved_source_equivalence='196 actual new-source/object hash matches verified; not fallback to failed T2256 generation',fresh_Thor_ELF=m['fresh_Thor_ELF'],gates=m['gates'],pending=['Existing Thor run collection/typed Normandy witness, no relaunch','F3 trace-OFF runtime/context closure and generated support ABI matching','Whole harness emulator, new NRO link/check_nro/global_gate/review/ISA and physical validation'],diagnostic_changed=False,compiled=False,linked=False,Thor_launched=False)
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n');M=W/'metadata/tasks/T2297';M.mkdir(parents=True,exist_ok=True);(M/'verification.json').write_text(json.dumps(v,indent=2)+'\n');print('PASS466_EACH_270_NEW196_EQUIVALENT; no Normandy claim',flush=True)
