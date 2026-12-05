"""T3697: immutable four-variant incremental ISA audit; no candidate writes.
Caches proof by exact input/relocated-object hash, never by logical object name.
Missing pre-relocation bytes block PASS even if the final ELF remains readable.
"""
import argparse,json,hashlib,subprocess,struct,sys
from pathlib import Path
from compare import parse,sha
from elf import read,delta

def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def archive(path):
 data=path.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;strings=b'';members={}
 while pos<len(data):
  header=data[pos:pos+60];assert len(header)==60 and header[58:]==b'`\n';size=int(header[48:58]);name=header[:16].decode().strip();payload=data[pos+60:pos+60+size];pos+=60+size+(size&1)
  if name=='//':strings=payload;continue
  if name in ['/','/SYM64/']:continue
  if name.startswith('/')and name[1:].isdigit():offset=int(name[1:]);name=strings[offset:strings.index(b'/\n',offset)].decode()
  else:name=name.rstrip('/')
  assert name not in members,('duplicate archive member',name);members[name]=payload
 return members

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--repo',type=Path,default=Path('/mnt/v/masseffect/me1-sw2'));ap.add_argument('--output',type=Path);ap.add_argument('--variants',nargs='+',choices=['off-control','off-async','on-control','on-async']);a=ap.parse_args();R=a.repo;O=a.output or R/'out/t3697';O.mkdir(parents=True,exist_ok=True)
 B=Path('/tmp/me1-build/t3697-isa');B.mkdir(parents=True,exist_ok=True)
 recovered=O/'objects';recovered.mkdir(exist_ok=True)
 auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
 receipt_path=R/'out/t3683/receipt.json';assert sha(receipt_path)=='e015f83dcaa239a7525eacf5e7801c9a4ad4d3ca49ef00705b750bbebf877731'
 parent_receipt=load(receipt_path);assert parent_receipt['ISA']=='PASS';parentpath=Path(parent_receipt['verdict']['path']);assert sha(parentpath)==parent_receipt['verdict']['sha256'];parent=load(parentpath);assert parent['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
 # Direct known set contains all T3682 ASYNC hashes; union its parent for OFF provider.
 known={x['sha256']:dict(input=x['input'],verdict=str(parentpath)) for x in parent['inherited']}
 parents=[parentpath]
 previous=load(parent['parent_receipt']['path']);assert sha(parent['parent_receipt']['path'])==parent['parent_receipt']['sha256'];assert previous['ISA']=='PASS';pp=Path(previous['verdict']['path']);assert sha(pp)==previous['verdict']['sha256'];parents.append(pp)
 for vp in parents:
  verdict=load(vp);assert verdict['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA'
  for x in verdict['inherited']:known[x['sha256']]=dict(input=x['input'],verdict=str(vp))
  for x in verdict['audited']:
   for k in ['input_proof','linked_proof']:
    proof=x[k]
    if proof:assert sha(proof['report'])==proof['sha256']
   known[x['input_sha256']]=dict(input=x['input'],verdict=str(vp))
 batchpath=R/'out/t3696/receipt.json';batchhash=sha(batchpath);batch=load(batchpath);assert batch['commit']=='373d7a77f0c89f1b5ed932e83816c2eb87b326e9'
 proof_cache={};receipts={};global_hashes={}
 # Persisted proof reuse is bound to the exact report AND audited payload bytes.
 for old in O.glob('*/verdict.json'):
  verdict=load(old)
  for item in verdict.get('audited',[]):
   for key in ['input_proof','linked_proof']:
    proof=item[key];payload=recovered/(proof['payload_sha256']+'.o')
    assert sha(proof['report'])==proof['sha256'] and sha(payload)==proof['payload_sha256']
    assert not proof['returncode'] and not proof['prohibited'] and not proof['sve_sme']
    proof_cache[proof['payload_sha256']]=proof
 new_audits=0
 def isa(payload):
  nonlocal new_audits
  h=hashlib.sha256(payload).hexdigest()
  if h in proof_cache:return proof_cache[h]
  new_audits+=1
  inp=recovered/(h+'.o');inp.write_bytes(payload);out=O/(h+'.isa.json');p=subprocess.run(['python3',str(auditor),str(inp),str(out)],capture_output=True,text=True);out.with_suffix('.log').write_text(p.stdout+p.stderr);assert out.exists(),p.stderr;r=load(out)
  proof=dict(report=str(out),sha256=sha(out),payload_sha256=h,decoded_words=r['decoded_words'],prohibited=r['prohibited'],sve_sme=r['observed_sme_sve'],returncode=p.returncode);proof_cache[h]=proof;return proof
 for name,row in batch['variants'].items():
  C=R/'out/t3696'/name.replace('-','/');D=O/name;D.mkdir(exist_ok=True);manifest=C/'review-isa-inputs.json';assert sha(manifest)==row['review_sha256'];entry=load(manifest);expected=row['delivery']['sha256'];assert sha(entry['nro'])==entry['sha256']==expected;assert sha(entry['elf'])==entry['elf_sha256']==row['delivery']['final_elf_sha256']
  for f in entry['files']:assert sha(f['path'])==f['sha256'],f['path']
  if a.variants and name not in a.variants:
   rp=D/'receipt.json';rec=load(rp);assert rec['ISA']=='PASS' and rec['sha256']==expected and rec['elf_sha256']==entry['elf_sha256'];assert rec['manifest_sha256']==sha(manifest);assert sha(rec['verdict']['path'])==rec['verdict']['sha256']
   receipts[name]=dict(path=str(rp),sha256=sha(rp),ISA='PASS',nro_sha256=expected)
   print(name,'PRESERVED PASS',sha(rp),flush=True);continue
  loads,rows=parse(C/'switch.map');binary,sections,_,ph=read(Path(entry['elf']));exsecs={n:s for n,s in sections.items() if s[2]&4 and s[5]};inputs={};hashes={};missing=[]
  # Archives are immutable and may preserve members even after cache objects were overwritten.
  ar=load(C/'archive-receipt.json');assert sha(ar['archive'])==ar['sha256'];members=archive(Path(ar['archive']));saved={hashlib.sha256(v).hexdigest():v for v in members.values()}
  for rec in entry['receipts']:assert sha(rec['path'])==rec['sha256']
  expected_objects={rec['object']:rec['object_sha256'] for rec in entry['receipts']}
  for p in sorted(loads):
   expected_object=expected_objects.get(p);current=sha(p)
   if expected_object and current!=expected_object:
    if expected_object in saved:payload=saved[expected_object]
    elif (recovered/(expected_object+'.o')).exists():
     payload=(recovered/(expected_object+'.o')).read_bytes();assert hashlib.sha256(payload).hexdigest()==expected_object
    else:missing.append(dict(input=p,expected_sha256=expected_object,current_sha256=current,reason='pre-relocation object overwritten in shared build cache'));continue
   else:payload=Path(p).read_bytes()
   hashes[p]=hashlib.sha256(payload).hexdigest();global_hashes[p]=current
   if payload[:8]==b'!<arch>\n':
    for n,b in archive(Path(p)).items():inputs[p+'('+n+')']=b
   else:inputs[p]=payload
  selected={r['input'] for r in rows if r['input'] in inputs};byinput={}
  for r in rows:byinput.setdefault(r['input'],[]).append(r)
  inherited=[];audited=[];blockers=list(missing);covered=[]
  for full in sorted(selected):
   payload=inputs[full];h=hashlib.sha256(payload).hexdigest();spans=byinput[full];used=[];obj=B/'input.o';obj.write_bytes(payload);raw,ss,_,_=read(obj);patched=bytearray(raw)
   for span in spans:
    address,size=span['address'],span['bytes'];target=next((s for s in exsecs.values() if s[3]<=address and address+size<=s[3]+s[5]),None)
    if target is None:continue
    section=ss.get(span['section'])
    if section is None or not section[2]&4:continue
    assert size==section[5],(full,span,section)
    off=target[4]+address-target[3];patched[section[4]:section[4]+size]=binary[off:off+size];used.append(span);covered.append((address,address+size,full))
   if not used:continue
   if h in known:inherited.append(dict(input=full,sha256=h,baseline=known[h],spans=used));continue
   pa=isa(payload);pb=isa(patched);audited.append(dict(input=full,input_sha256=h,input_proof=pa,linked_proof=pb,spans=used))
   for label,proof in [('input',pa),('linked',pb)]:
    if proof['returncode'] or proof['prohibited'] or proof['sve_sme']:blockers.append(dict(input=full,phase=label,proof=proof))
   print(name,'AUDITED',len(audited),full,flush=True)
  gaps=[]
  for n,s in exsecs.items():
   start,end=s[3],s[3]+s[5];cursor=start
   for aa,bb,who in sorted(covered):
    if bb<=start or aa>=end:continue
    if aa>cursor:gaps.append((cursor,aa,n))
    cursor=max(cursor,bb)
   if cursor<end:gaps.append((cursor,end,n))
  gapresults=[]
  for aa,bb,n in gaps:
   s=exsecs[n];data=binary[s[4]+aa-s[3]:s[4]+bb-s[3]];ok=not any(data) or len(data)%4==0 and all(data[i:i+4] in (b'\0'*4,bytes.fromhex('1f2003d5')) for i in range(0,len(data),4));gapresults.append(dict(address=aa,bytes=bb-aa,section=n,padding_only=ok))
   if not ok:blockers.append(dict(unmapped_executable_span=[aa,bb,n],first_bytes=data[:32].hex()))
  nro=Path(entry['nro']).read_bytes();off,size=struct.unpack_from('<II',nro,32);ex=[p for p in ph if p[0]==1 and p[1]&1];assert off==0 and len(ex)==1;p=ex[0];assert p[3]==0 and p[5]<=size and nro[128:p[5]]==binary[p[2]+128:p[2]+p[5]]
  original=Path(C/'switch.elf').read_bytes();patches=[dict(offset=i,before=b,after=c) for i,b,c in delta(original,binary)];assert len(patches)==5 and all(x['after']=='1f2003d5' and x['before'] in ('21253bd5','aed03bd5','bfd01bd5') for x in patches)
  for f in entry['files']:assert sha(f['path'])==f['sha256'],f['path']
  assert sha(manifest)==row['review_sha256'] and sha(entry['nro'])==expected
  verdict=dict(task='T3697',variant=name,status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA' if not blockers else 'BLOCKED',nro_sha256=expected,elf_sha256=entry['elf_sha256'],manifest_sha256=sha(manifest),parent_receipt=dict(path=str(receipt_path),sha256=sha(receipt_path)),input_hashes=hashes,inherited=inherited,audited=audited,blockers=blockers,executable_sections={n:dict(address=s[3],bytes=s[5]) for n,s in exsecs.items()},padding=gapresults,elf_nro_identical_executable_bytes=p[5]-128,patches=patches,limits=['ISA only; no graphics or global source provenance claim.','Original object hash inherits previous ISA; new object audited before/after relocation; unchanged object relocation semantics inherited from T3682.'])
  save(D/'verdict.json',verdict);rec=dict(task='T3697',variant=name,ISA='PASS' if not blockers else 'BLOCKED',nro=entry['nro'],sha256=expected,elf_sha256=entry['elf_sha256'],verdict=dict(path=str(D/'verdict.json'),sha256=sha(D/'verdict.json')),manifest_sha256=sha(manifest),inherited_objects=len(inherited),audited_objects=len(audited),blockers=blockers);save(D/'receipt.json',rec);receipts[name]=dict(path=str(D/'receipt.json'),sha256=sha(D/'receipt.json'),ISA=rec['ISA'],nro_sha256=expected);print(name,rec['ISA'],'inherited',len(inherited),'audited',len(audited),'blockers',len(blockers),flush=True)
 missing_objects={}
 for name,rec in receipts.items():
  for item in load(rec['path'])['blockers']:
   if 'expected_sha256' in item:missing_objects.setdefault(item['expected_sha256'],dict(item,variants=[]))['variants'].append(name)
 save(O/'missing-objects.json',list(missing_objects.values()))
 assert sha(batchpath)==batchhash
 for p,h in global_hashes.items():assert sha(p)==h,('input changed during audit',p)
 save(O/'receipt.json',dict(task='T3697',ISA='PASS' if all(r['ISA']=='PASS' for r in receipts.values()) else 'BLOCKED',source_batch=dict(path=str(batchpath),sha256=batchhash),parent_receipt=dict(path=str(receipt_path),sha256=sha(receipt_path)),variants=receipts,unique_payload_proofs=len(proof_cache),new_payload_audits_this_run=new_audits,candidates_modified=False))
if __name__=='__main__':main()
