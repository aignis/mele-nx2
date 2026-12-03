import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
image=a.root/'out/wt-yield/out/lift/guest_image.bin';data=image.read_bytes(); corpus=a.root/'out/t2354-f41/emitted'
refs=[];fences=[];sources=[];publish=[];reuse=[];all_fences=0;final_fences=0
for src in sorted(corpus.glob('code_*/*.s')):
 text=src.read_text();finalpath=a.root/'out/t2354-f41/sources'/src.name; final=finalpath.read_text() if finalpath.exists() else ''; ins=[(int(m[1],16),m[2]) for m in re.finditer(r'// 0x([0-9a-f]+): ([^\n]+)',text)]
 for ix,((pc,op),(nxt,_)) in enumerate(zip(ins,ins[1:])):
  m=re.search(r'\[RIP([+-])0x([0-9a-f]+)\]',op)
  if m and 0<nxt-pc<=15:
   target=nxt+(1 if m[1]=='+' else -1)*int(m[2],16)
   if 0x2747780<=target<0x2747810 or target in (0x27578b8,0x27578c0):
    row=dict(pc=hex(pc),op=op,target=hex(target),source=str(src.relative_to(a.root)),bytes=data[pc:nxt].hex())
    refs.append(row)
    if target == 0x27477a8 and op.startswith('MOV ['):
     publish.append(dict(**row,preceded_by_MFENCE=ix>0 and ins[ix-1][1]=='MFENCE', preceding_instructions=[(hex(q),v) for q,v in ins[max(0,ix-2):ix]]))
    if target == 0x27477b8 and op.startswith('MOV RAX,'):
     reuse.append(dict(**row,next_MFENCE=ins[ix+1][1]=='MFENCE'))
  if op=='MFENCE':
   block=text.split('// '+hex(pc)+': MFENCE',1)[1].split('// ',1)[0].strip().splitlines()[0];assert block=='dmb ish',(hex(pc),block);assert data[pc:pc+3]==bytes.fromhex('0faef0');all_fences+=1
   finalblock=final.split('// '+hex(pc)+': MFENCE',1)[1].strip().splitlines()[0];assert finalblock=='dmb ish',(hex(pc),finalblock);final_fences+=1
  if op=='MFENCE' and 0x8fd680<=pc<0x8fe078:
   block=text.split('// '+hex(pc)+': MFENCE',1)[1].split('// ',1)[0].strip().splitlines()[0];assert block=='dmb ish',(hex(pc),block);assert data[pc:pc+3]==bytes.fromhex('0faef0');fences.append(hex(pc))
 if any(0x8fd680<=pc<0x8fe078 for pc,_ in ins):sources.append(dict(path=str(src.relative_to(a.root)),sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
(a.out/'xrefs.json').write_text(json.dumps(refs,indent=2)+'\n')
r=dict(image=str(image.relative_to(a.root)),image_sha256=hashlib.sha256(data).hexdigest(),sources=sources,fences_preserved=fences,xrefs=len(refs),scope='Direct RIP-relative references in E2 emitted corpus only; aliases and indirect callers require separate review')
(a.out/'publication-sites.json').write_text(json.dumps(publish,indent=2)+'\n');r['all_MFENCE_preserved']=all_fences;r['publication_sites']=len(publish);r['publication_without_immediate_MFENCE']=[x['pc'] for x in publish if not x['preceded_by_MFENCE']];r['reuse_reads']=len(reuse);r['reuse_reads_next_MFENCE']=sum(x['next_MFENCE'] for x in reuse)
r['publication_immediate_fence']=sum(x['preceded_by_MFENCE'] for x in publish)
exceptions=[x for x in publish if not x['preceded_by_MFENCE']]
assert {x['pc'] for x in exceptions}=={'0x8f6ac0','0xf6d38a','0x162fb70','0x1bf31d9'}
for x in exceptions:
 if x['pc']=='0x8f6ac0':continue
 assert x['preceding_instructions'][0][1]=='MFENCE'
 assert re.fullmatch(r'MOV RAX, \[(RBP|RSP).*\]',x['preceding_instructions'][1][1])
r['publication_stack_reload_after_fence']=3;r['initialization_stores']=1
r['final_source_MFENCE_preserved']=final_fences
receiptpath=a.root/'out/t2354-f41/compile-receipts/code_174.json';receipt=json.loads(receiptpath.read_text());used=a.root/'out/t2354-f41/sources/code_174.s';obj=a.root/'out/t2354-f41/objects/code_174.o'
assert hashlib.sha256(used.read_bytes()).hexdigest()==receipt['sources'][0]['sha256_before']==receipt['sources'][0]['sha256_after']
assert hashlib.sha256(obj.read_bytes()).hexdigest()==receipt['object']['sha256']
r['consumer_producer_object_receipt']={'source_sha256':receipt['sources'][0]['sha256_before'],'object_sha256':receipt['object']['sha256'],'receipt_sha256':hashlib.sha256(receiptpath.read_bytes()).hexdigest()}
(a.out/'scan.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k not in ('publication_without_immediate_MFENCE','sources','fences_preserved')}))
