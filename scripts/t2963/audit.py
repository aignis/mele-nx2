# Run under WSL. Full executable-section scan plus byte-identical function reuse inventory.
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t2963';OUT.mkdir(exist_ok=True)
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
base=Elf(ROOT/'out/t2905/t2905-unwind-abort.elf');assert sha(base.path)=='43ba299c19021a070f90a941305a14f192c9bfdf1b56891f5b372cc1f9accfb5'
receipt=json.loads((ROOT/'out/t2961/receipt.json').read_text())
for a in receipt['artifacts']:assert sha(ROOT/a['path'])==a['sha256']
original=Elf(ROOT/'out/t2961/t2957-composed.elf');candidate=Elf(ROOT/'out/t2961/t2957-package.elf')
# Compare all executable bytes of packaged and original ELF: only known five guarded sysregs may be NOPed.
patches=[]
for a,b in zip(original.sec,candidate.sec):
 assert a==b
 if not a[2]&4 or a[1]!=1:continue
 for off in range(a[4],a[4]+a[5],4):
  x=original.b[off:off+4];y=candidate.b[off:off+4]
  if x!=y:
   assert y==bytes.fromhex('1f2003d5');patches.append(dict(address=hex(a[3]+off-a[4]),before=x.hex(),after=y.hex()))
assert len(patches)==5
unpatched_base=Elf(ROOT/'out/t2905/t2905-relinked.elf');baseline_patches=[]
for a,b in zip(unpatched_base.sec,base.sec):
 if not a[2]&4 or a[1]!=1:continue
 assert a==b
 for off in range(a[4],a[4]+a[5],4):
  x=unpatched_base.b[off:off+4];y=base.b[off:off+4]
  if x!=y:baseline_patches.append((x.hex(),y.hex()))
assert sorted(baseline_patches)==sorted((x['before'],x['after']) for x in patches)
scan=candidate.scan();guards=candidate.guard();prior=json.loads((ROOT/'out/t2905/isa-final.json').read_text())
# Guarded instruction words must be exactly the inherited observations, modulo addresses.
old=sorted((fn,re.search(r':\s*([0-9a-f]{8})',line)[1]) for fn,line in prior['observed_sme_sve'])
new=sorted((x['function'],x['opcode']) for x in scan['guarded']);assert old==new
reuse=[];distinct=[];base_index={}
for (name,addr),(addr,size,data) in base.func.items():base_index.setdefault((name,hashlib.sha256(data).hexdigest()),[]).append(addr)
for (name,addr),(addr,size,data) in candidate.func.items():
 digest=hashlib.sha256(data).hexdigest();r=dict(name=name,address=hex(addr),bytes=size,sha256=digest)
 if (name,digest) in base_index:r['baseline_addresses']=[hex(x) for x in base_index[name,digest]];reuse.append(r)
 else:distinct.append(r)
objs=json.loads((ROOT/'out/t2961/link-receipt.json').read_text());objects=[]
for o in objs['objects']:
 p=Path(o['object']);assert sha(p)==o['object_sha256'];objects.append(dict(path=str(p),sha256=sha(p),source_sha256=o['source_sha256']))
assert 'RESULT: PASS' in (ROOT/'out/t2961/check_nro.log').read_text()
(OUT/'functions.json').write_text(json.dumps(dict(byte_identical=reuse,distinct=distinct),indent=2)+'\n')
# Bind every executable section to the exact NRO payload. Only the NRO header
# (non-instruction fields at 0x10..0x7f) is rewritten by elf2nro.
nro=(ROOT/'out/t2961/t2957-probe.nro').read_bytes();bound=0
for sec in candidate.sec:
 if not sec[2]&4 or sec[1]!=1:continue
 addr,size,off=sec[3],sec[5],sec[4]
 start=max(addr,0x80)
 if start<addr+size:
  payload=candidate.b[off+start-addr:off+size]
  assert nro[start:start+len(payload)]==payload,('NRO text mismatch',hex(start))
  bound+=len(payload)
assert nro[:4]==candidate.b[candidate.sec[next(i for i,x in enumerate(candidate.sec) if x[2]&4 and x[3]==0)][4]:][:4]
inherited=[]
old_receipt=json.loads((ROOT/'out/t2889/receipt.json').read_text())
for x in old_receipt['inherited_platform_libraries']+[x for x in old_receipt['artifacts'] if x['path'].endswith('.a')]:
 p=Path(x['path']);assert sha(p)==x['sha256'];inherited.append(dict(path=str(p),sha256=sha(p),baseline='T2889 retained by T2905'))
old_objects=json.loads((ROOT/'out/t2905/relink-receipt.json').read_text())
for x in old_objects['objects']:
 if x['object'] in objs['link_command']:
  p=Path(x['object']);assert sha(p)==x['sha256'];inherited.append(dict(path=str(p),sha256=sha(p),baseline='T2905 startup object'))
p=ROOT/'out/t2905/unwind-dw2.o';assert sha(p)==old_objects['unwind_sha256'];inherited.append(dict(path=str(p),sha256=sha(p),baseline='T2905 rebuilt unwinder'))
(OUT/'inherited-inputs.json').write_text(json.dumps(inherited,indent=2)+'\n')
result=dict(task='T2963',status='PASS' if not(scan['prohibited'] or scan['unknown']) else 'FAIL',nro_sha256=sha(ROOT/'out/t2961/t2957-probe.nro'),elf_sha256=sha(original.path),packaged_elf_sha256=sha(candidate.path),baseline_elf_sha256=sha(base.path),objects=objects,nro_bound_executable_bytes=bound,inherited_inputs='out/t2963/inherited-inputs.json',guard_proofs=guards,package_patches=patches,scan=scan,identical_functions=len(reuse),distinct_functions=len(distinct),scope='All SHF_EXECINSTR words scanned including linked startup; function hashes identify exact reuse. ISA only, no physical/runtime correctness claim.')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['objects','scan','package_patches','guard_proofs']},indent=2));print('words',scan['scanned_words'],'prohibited',len(scan['prohibited']),'unknown',len(scan['unknown']))
sys.exit(0 if result['status']=='PASS' else 1)
