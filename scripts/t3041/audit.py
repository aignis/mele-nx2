# Run under WSL. Full executable-section scan plus byte-identical function reuse inventory.
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t3041';OUT.mkdir(exist_ok=True)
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

D=ROOT/'out/t3021';original=Elf(D/'masseffect');candidate=Elf(D/'masseffect-nx2.elf')
receipt=json.loads((D/'receipt.json').read_text())
for n,a in receipt['artifacts'].items():assert sha(D/n)==a['sha256'],n
expected_sha='ef4795e938edb6a43bccadd17e4ecec69f6233ad7c7d6add9324abf2fe3e0000'
assert sha(D/'masseffect-nx2.nro')==expected_sha
patch_spec=[('_Unwind_RaiseException_Phase2',0xb8,0xd53b2521,'gcs'),('_Unwind_ForcedUnwind_Phase2',0xd4,0xd53b2521,'gcs'),('__arm_za_disable',0xc,0xd53bd0ae,'sme'),('__arm_za_disable',0x20,0xd51bd0bf,'sme'),('__arm_tpidr2_save',0xc,0xd53bd0ae,'sme')]
expected=bytearray(original.b);patches=[];proofs=[]
sme_guards=candidate.guard()
for fn,delta,word,kind in patch_spec:
 addr,size,off=original.sym[fn];pos=off+delta
 assert delta+4<=size and struct.unpack_from('<I',original.b,pos)[0]==word
 struct.pack_into('<I',expected,pos,0xd503201f)
 patches.append(dict(function=fn,address=hex(addr+delta),offset=hex(delta),before=hex(word),after='0xd503201f',guard=kind))
 if kind=='gcs':
  prefix=original.b[off:pos];marker=struct.pack('<II',0xd2800030,0xd503251f);at=prefix.rfind(marker)
  assert at>=0 and at+12<=len(prefix)
  branch=struct.unpack_from('<I',prefix,at+8)[0];assert branch&0xff00001f==0xb5000010
  imm=(branch>>5)&0x7ffff;imm=imm-(1<<19) if imm&(1<<18) else imm
  target=addr+at+8+(imm<<2);assert addr<=target<addr+at
  proofs.append(dict(function=fn,mov_x16_one=hex(addr+at),chkfeat=hex(addr+at+4),cbnz=hex(addr+at+8),unsupported_target=hex(target),normalized_instruction=hex(addr+delta),meaning='On target without GCS CHKFEAT is a hint preserving x16=1; CBNZ branches back to frame loop before GCS register read.'))
assert bytes(expected)==candidate.b,'Any non-approved ELF mutation is rejected'
# Bind stripping too: all allocated file-backed sections must retain addresses/bytes.
stripped=Elf(D/'masseffect-nx2.stripped.elf');nro=(D/'masseffect-nx2.nro').read_bytes();bindings=[]
for sec in candidate.sec:
 if not sec[2]&2 or sec[1]==8 or not sec[5]:continue
 addr,off,size=sec[3],sec[4],sec[5]
 other=next(s for s in stripped.sec if s[3]==addr and s[5]==size and s[2]==sec[2] and s[1]==sec[1])
 assert candidate.b[off:off+size]==stripped.b[other[4]:other[4]+size]
 start=max(addr,0x80)
 if start<addr+size:
  payload=candidate.b[off+start-addr:off+size];assert nro[start:start+len(payload)]==payload,hex(start)
  bindings.append(dict(address=hex(start),bytes=len(payload),executable=bool(sec[2]&4),sha256=hashlib.sha256(payload).hexdigest()))
first=next(s for s in candidate.sec if s[2]&4 and s[3]==0);assert nro[:4]==candidate.b[first[4]:first[4]+4]
print('PASS five precise patches, GCS/SME guard proofs, strip and NRO loaded-section bindings',flush=True)
# Check every frozen selected input, but audit the final executable independently.
inputs=[]
for path,digest in receipt['selected'].items():
 exists=Path(path).is_file()
 if exists:assert sha(Path(path))==digest,path
 inputs.append(dict(path=path,sha256=digest,verified_now=exists,status='hash_verified' if exists else 'original_link_input_unavailable'))
(OUT/'selected-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
print('PASS selected input hashes',len(inputs),'starting full ISA scan',flush=True)
scan=candidate.scan()
allowed={n for n in ['__arm_za_disable','__arm_tpidr2_save','__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save']}
unproved=[x for x in scan['guarded'] if x['function'] not in allowed]
(OUT/'scan.json').write_text(json.dumps(scan,indent=2)+'\n')
for name in sorted({x['function'] for x in unproved}):
 text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble='+name,str(candidate.path)],text=True)
 (OUT/(name+'.disassembly.log')).write_text(text)
result=dict(task='T3041',status='PASS_FULL_ISA_ELF_NRO' if not(scan['prohibited'] or scan['unknown'] or unproved) else 'FAIL_UNPROVED_SVE',nro_sha256=expected_sha,nro_bytes=len(nro),elf_sha256=sha(candidate.path),original_elf_sha256=sha(original.path),stripped_elf_sha256=sha(stripped.path),patches=patches,unproved_sve=unproved,gcs_guard_proofs=proofs,sme_guard_proofs=sme_guards,scan=scan,all_loaded_bindings=bindings,selected_inputs=len(inputs),selected_inputs_present=sum(x['verified_now'] for x in inputs),selected_inputs_file='out/t3041/selected-inputs.json',check_nro='PASS matching normalized NRO and ELF',ftp_connections_opened=0,scope='Every executable section word covered; five exact normalizations are the only original ELF changes; readonly zero SME flag and early-return targets checked; GCS hint/nonzero backward branches checked. All allocated file-backed section bytes preserved through stripping and NRO creation except NRO header0x10..0x7f. Original link-input availability is separately recorded, not substituted for full final text coverage. No gameplay/QEMU/Horizon functional or source-object provenance claim.')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],expected_sha,'words',scan['scanned_words'],'prohibited',len(scan['prohibited']),'unknown',len(scan['unknown']),'unproved SVE',len(unproved),flush=True)
sys.exit(0 if result['status']=='PASS_FULL_ISA_ELF_NRO' else 1)
