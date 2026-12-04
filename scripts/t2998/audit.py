# Run under WSL. Full executable-section scan plus byte-identical function reuse inventory.
import hashlib,json,re,struct,subprocess,sys
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2');OUT=ROOT/'out/t2998';OUT.mkdir(exist_ok=True)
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

reference=Elf(ROOT/'out/t2971/t2957-package.elf')
candidate=Elf(ROOT/'out/t2996/t2994-package.elf')
original=Elf(ROOT/'out/t2996/t2994-composed.elf')
assert sha(reference.path)=='be8ed7f38d69444f753b9c4008740110443c85b9cc0aada2cfa78caa2eb2ab4b'
receipt=json.loads((ROOT/'out/t2996/receipt.json').read_text())
for a in receipt['artifacts']:assert sha(ROOT/a['path'])==a['sha256']
prior=json.loads((ROOT/'out/t2972/full/audit.json').read_text());assert prior['status']=='PASS'
scan=candidate.scan();guards=candidate.guard()
assert sorted((x['function'],x['opcode']) for x in scan['guarded'])==sorted((x['function'],x['opcode']) for x in prior['scan']['guarded'])
patches=[]
for a,b in zip(original.sec,candidate.sec):
 assert a==b
 if not a[2]&4 or a[1]!=1:continue
 for off in range(a[4],a[4]+a[5],4):
  x=original.b[off:off+4];y=candidate.b[off:off+4]
  if x!=y:
   assert y==bytes.fromhex('1f2003d5');patches.append(dict(address=hex(a[3]+off-a[4]),before=x.hex(),after=y.hex()))
assert sorted((x['before'],x['after']) for x in patches)==sorted((x['before'],x['after']) for x in prior['package_patches'])
old=json.loads((ROOT/'out/t2971/link-receipt.json').read_text());new=json.loads((ROOT/'out/t2996/link-receipt.json').read_text())
old_inputs={x['path']:x for x in old['inputs']};identical=[];changed=[]
for x in new['inputs']:
 path=Path(x['path']);assert sha(path)==x['sha256'],str(path)
 if x['path'] in old_inputs:
  assert x['sha256']==old_inputs[x['path']]['sha256'];identical.append(x)
 else:
  assert path.name in {'switch_perf.cpp.o','t2994_marks.o'},str(path)
  changed.append(x)
assert len(changed)==2
for x in changed:
 path=Path(x['path'])
 dump=subprocess.check_output(['/usr/bin/llvm-objdump-19','-dr','-z',str(path)],text=True)
 (OUT/(path.name+'.disassembly.log')).write_text(dump)
 assert '<unknown>' not in dump
bound=[];nro=(ROOT/'out/t2996/t2994-profiler.nro').read_bytes()
for sec in candidate.sec:
 if not sec[2]&4 or sec[1]!=1:continue
 addr,size,off=sec[3],sec[5],sec[4];start=max(addr,0x80)
 if start<addr+size:
  payload=candidate.b[off+start-addr:off+size];assert nro[start:start+len(payload)]==payload
  bound.append(dict(address=hex(start),bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest()))
assert nro[:4]==candidate.b[candidate.sec[next(i for i,x in enumerate(candidate.sec) if x[2]&4 and x[3]==0)][4]:][:4]
reuse=[];different=[];idx={(name,hashlib.sha256(data).hexdigest()) for (name,_),(addr,size,data) in reference.func.items()}
for (name,_),(addr,size,data) in candidate.func.items():
 row=dict(name=name,address=hex(addr),bytes=size,sha256=hashlib.sha256(data).hexdigest())
 (reuse if (name,row['sha256']) in idx else different).append(row)
(OUT/'functions.json').write_text(json.dumps(dict(identical=reuse,different=different),indent=2)+'\n')
assert 'RESULT: PASS' in (ROOT/'out/t2996/check_nro.log').read_text()
assert (ROOT/'out/t2996/qemu-fiber.log').read_text().startswith('PASS ')
assert (ROOT/'out/t2996/qemu-exception.log').read_text().startswith('PASS ')
binding=json.loads((ROOT/'out/t2996/qemu-binding.json').read_text());assert binding['fiber_bytes_identical'] and binding['unwinder_sha256']=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b'
result=dict(task='T2998',status='PASS' if not(scan['prohibited'] or scan['unknown']) else 'FAIL',nro_sha256=hashlib.sha256(nro).hexdigest(),nro_bytes=len(nro),packaged_elf_sha256=sha(candidate.path),composed_elf_sha256=sha(original.path),reference_elf_sha256=sha(reference.path),scan=scan,guard_proofs=guards,package_patches=patches,identical_inputs=identical,changed_inputs=changed,identical_functions=len(reuse),different_functions=len(different),nro_bindings=bound,scope='ISA scan of every executable word; inherited SME/SVE guarded exactly as T2971; QEMU tests unchanged fiber/unwinder only, no Horizon startup or physical proof')
(OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['status','nro_sha256','nro_bytes','identical_functions','different_functions']},indent=2))
print('identical inputs',len(identical),'changed inputs',len(changed),'words',scan['scanned_words'],'prohibited',len(scan['prohibited']),'unknown',len(scan['unknown']))
sys.exit(0 if result['status']=='PASS' else 1)
