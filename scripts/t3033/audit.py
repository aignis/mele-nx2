# Run under WSL. Full executable-section scan plus byte-identical function reuse inventory.
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t3033';OUT.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Elf:
 def __init__(self,path):
  self.path=path;self.b=path.read_bytes();b=self.b
  off=struct.unpack_from('<Q',b,40)[0];stride,n=struct.unpack_from('<HH',b,58)
  self.sec=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*stride) for i in range(n)];self.sym={};self.func={}
  for s in self.sec:
   if s[1]!=2:continue
   st=self.sec[s[6]];strings=b[st[4]:st[4]+st[5]]
   for pos in range(s[4],s[4]+s[5],s[9]):
    name,info,other,index,addr,size=struct.unpack_from('<IBBHQQ',b,pos)
    if not name or not 0<index<len(self.sec):continue
    name=strings[name:strings.find(b'\0',name)].decode(errors='replace');q=self.sec[index]
    self.sym[name]=(addr,size,q[4]+addr-q[3])
    if info&15==2 and size and q[2]&4:self.func[(name,addr)]=(addr,size,b[q[4]+addr-q[3]:q[4]+addr-q[3]+size])
 def guard(self):
  flag=self.sym['__aarch64_have_sme'];assert self.b[flag[2]]==0
  assert all(not(q[2]&1) for q in self.sec if q[3]<=flag[0]<q[3]+q[5] and q[1]!=8)
  result=[]
  for name in ['__libgcc_arm_tpidr2_save','__libgcc_arm_za_disable']:
   addr,size,off=self.sym[name];adrp,load,branch=struct.unpack_from('<III',self.b,off)
   assert adrp&0x9f00001f==0x9000000e and load&0xffc003ff==0x394001ce
   imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2);imm=imm-(1<<21) if imm&(1<<20) else imm
   assert (addr&~4095)+(imm<<12)+((load>>10)&0xfff)==flag[0]
   assert branch&0xff00001f==0x3400000e
   jump=(branch>>5)&0x7ffff;jump=jump-(1<<19) if jump&(1<<18) else jump
   target=addr+8+(jump<<2);assert addr+12<=target<addr+size
   assert struct.unpack_from('<I',self.b,off+target-addr)[0]==0xd65f03c0
   result.append(dict(function=name,flag=hex(flag[0]),flag_zero_readonly=True,branch_to_ret=hex(target)))
  return result
 def scan(self):
  p=subprocess.Popen(['/usr/bin/llvm-objdump-19','-d','-z',str(self.path)],stdout=subprocess.PIPE,text=True)
  words={};fn='';bad=[];guarded=[];unknown=[];mnemonics={}
  for line in p.stdout:
   f=re.match(r'^([0-9a-f]+) <(.+)>:$',line.strip())
   if f:fn=f.group(2)
   m=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)',line)
   if not m:
    d=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} ){3}[0-9a-f]{2})\s+(.+)',line)
    if d:
     assert d[3].strip().startswith('.word'),line
     words[int(d[1],16)]=d[2].replace(' ','')
    continue
   addr=int(m[1],16);asm=m[3].strip().lower();words[addr]=m[2];op=asm.split()[0];mnemonics[op]=mnemonics.get(op,0)+1
   if re.search(r'\b(?:smstop|smstart|addsvl|cntd)\b|\bstr\s+za\b',asm):guarded.append(dict(function=fn,address=hex(addr),opcode=m[2],asm=asm))
   elif re.search(r'\b(?:[zp][0-9]+)(?:\.|/|\b)|\b(?:axflag|xaflag|bfdot|bfcvt|bfmmla|smmla|ummla|usmmla|frint32x|frint32z|frint64x|frint64z|irg|addg|subg|stg|ldg|stzg|ldgm|stgm)\b|\b(?:tpidr_el0|tpidr2_el0|gcspr_el0|cntvct_el0)\b',asm):bad.append(dict(function=fn,address=hex(addr),asm=asm))
   if '<unknown>' in asm or op=='.inst':unknown.append(dict(function=fn,address=hex(addr),asm=asm))
  assert p.wait()==0
  expected=sum(s[5]//4 for s in self.sec if s[2]&4 and s[1]==1)
  assert len(words)==expected,(len(words),expected)
  return dict(scanned_words=len(words),executable_bytes=4*len(words),prohibited=bad,guarded=guarded,unknown=unknown,mnemonics=mnemonics)

base_dir=ROOT/'out/t2745/t2731';cand_dir=ROOT/'out/t3030'
base=Elf(base_dir/'switch-nx2.elf');candidate=Elf(cand_dir/'switch-nx2.elf');original=Elf(cand_dir/'switch.elf')
verify=json.loads((cand_dir/'verification.json').read_text())
for name,a in verify['artifacts'].items():assert sha(cand_dir/name)==a['sha256']
baseline_receipt=ROOT/'out/t2745/isa/t2731/receipt.json'
prior=json.loads(baseline_receipt.read_text());assert prior['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED'
old=json.loads((base_dir/'identity.json').read_text());new=json.loads((cand_dir/'identity.json').read_text())
loads={l[5:].strip() for l in (cand_dir/'switch.map').read_text().splitlines() if l.startswith('LOAD ')}
identical=[];different=[]
for path,digest in new['selected'].items():
 assert sha(Path(path))==digest,path
 assert path in loads,path
 row=dict(path=path,sha256=digest)
 old_paths=[p for p,h in old['selected'].items() if h==digest]
 if old_paths:row['baseline_paths']=old_paths;identical.append(row)
 else:different.append(row)
assert {Path(x['path']).name for x in different}=={'main.o','drv0.o','libouncevk.a'}
scan=candidate.scan();guards=candidate.guard();base_guards=base.guard()
patches=[];baseline_patches=[]
for unpatched,patched,records in [(original,candidate,patches),(Elf(base_dir/'switch.elf'),base,baseline_patches)]:
 for a,b in zip(unpatched.sec,patched.sec):
  assert a==b
  if not a[2]&4 or a[1]!=1:continue
  for off in range(a[4],a[4]+a[5],4):
   x=unpatched.b[off:off+4];y=patched.b[off:off+4]
   if x!=y:
    assert y==bytes.fromhex('1f2003d5');records.append(dict(address=hex(a[3]+off-a[4]),before=x.hex(),after=y.hex()))
assert len(patches)==5
assert sorted((x['before'],x['after']) for x in patches)==sorted((x['before'],x['after']) for x in baseline_patches)
# Every remaining SVE/SME observation must be in the proved early-return guards.
assert all(x['function'] in ['__libgcc_arm_tpidr2_save','__libgcc_arm_za_disable'] for x in scan['guarded'])
for x in different:
 if not x['path'].endswith('.o'):continue
 text=subprocess.check_output(['/usr/bin/llvm-objdump-19','-dr','-z',x['path']],text=True)
 (OUT/(Path(x['path']).name+'.disassembly.log')).write_text(text)
 assert '<unknown>' not in text
nro=(cand_dir/'T3030-gpu-scale.nro').read_bytes();bound=[]
for s in candidate.sec:
 if s[1]!=1 or not s[2]&4:continue
 start=max(s[3],0x80)
 if start<s[3]+s[5]:
  payload=candidate.b[s[4]+start-s[3]:s[4]+s[5]]
  assert nro[start:start+len(payload)]==payload
  bound.append(dict(address=hex(start),bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
first=next(s for s in candidate.sec if s[2]&4 and s[3]==0);assert nro[:4]==candidate.b[first[4]:first[4]+4]
loaded=[]
for s in candidate.sec:
 if s[1]==8 or not s[2]&2 or not s[5]:continue
 start=max(s[3],0x80)
 if start<s[3]+s[5]:
  payload=candidate.b[s[4]+start-s[3]:s[4]+s[5]]
  assert nro[start:start+len(payload)]==payload,('loaded NRO mismatch',hex(start))
  loaded.append(dict(address=hex(start),bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
# Compare functions for information only; relocated functions are not called new source.
index={(name,hashlib.sha256(data).hexdigest()) for (name,_),(addr,size,data) in base.func.items()};reused=0;changed=0
for (name,_),(addr,size,data) in candidate.func.items():
 if (name,hashlib.sha256(data).hexdigest()) in index:reused+=1
 else:changed+=1
assert 'RESULT: PASS' in (cand_dir/'check_nro.log').read_text()
result=dict(task='T3033',status='PASS_ISA_ELF_NRO' if not(scan['prohibited'] or scan['unknown']) else 'FAIL',nro_sha256=hashlib.sha256(nro).hexdigest(),nro_bytes=len(nro),packaged_elf_sha256=sha(candidate.path),original_elf_sha256=sha(original.path),baseline_elf_sha256=sha(base.path),baseline_audit_sha256=sha(baseline_receipt),identical_inputs=identical,remaining_inputs=different,scan=scan,guard_proofs=guards,baseline_guard_proofs=base_guards,package_patches=patches,nro_binding=bound,all_allocated_file_backed_bindings=loaded,identical_functions=reused,nonidentical_functions=changed,ftp_connections_opened=0,scope='All final executable words scanned, including linked portions of changed driver archive and all startup/library code. Selected inputs checked against link map and hashes. ISA and ELF->NRO identity only, not GPU scale correctness or physical performance. Inherited source-object provenance remains PARTIAL_DIAGNOSTIC.')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['status','nro_sha256','nro_bytes','identical_functions','nonidentical_functions']},indent=2));print('identical inputs',len(identical),'remaining',len(different),'words',scan['scanned_words'],'prohibited',len(scan['prohibited']),'unknown',len(scan['unknown']))
sys.exit(0 if result['status']=='PASS_ISA_ELF_NRO' else 1)
