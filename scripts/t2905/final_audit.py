"""Audit the exact T2905 relink and inherited, guarded SME helper bodies."""
import collections,hashlib,json,re,struct
from pathlib import Path
p=Path('V:/masseffect/me1-sw2/out/t2905')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
b=(p/'t2905-unwind-abort.elf').read_bytes()
shoff=struct.unpack_from('<Q',b,40)[0];sz,n=struct.unpack_from('<HH',b,58)
sections=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*sz) for i in range(n)];symbols={}
for s in sections:
 if s[1]!=2:continue
 st=sections[s[6]];strings=b[st[4]:st[4]+st[5]]
 for off in range(s[4],s[4]+s[5],s[9]):
  name,info,other,index,addr,size=struct.unpack_from('<IBBHQQ',b,off)
  if name and 0<index<len(sections):
   sec=sections[index];key=strings[name:strings.find(b'\0',name)].decode(errors='replace')
   symbols[key]=(addr,size,sec[4]+addr-sec[3])
old=json.loads((p/'isa.json').read_text());new=json.loads((p/'isa-final.json').read_text())
assert not new['prohibited']
unwinders={'execute_stack_op','uw_update_context_1','uw_update_context'}
assert sum('cntd' in line for fn,line in old['observed_sme_sve'] if fn in unwinders)==5
assert not any(fn in unwinders for fn,line in new['observed_sme_sve'])
def fingerprint(values):return collections.Counter((fn,tuple(line.split(':',1)[1].split())) for fn,line in values)
assert fingerprint([(fn,line) for fn,line in old['observed_sme_sve'] if fn not in unwinders])==fingerprint(new['observed_sme_sve'])
proof=[]
flag=symbols['__aarch64_have_sme'];assert b[flag[2]]==0
assert all(not (s[2]&1) for s in sections if s[3]<=flag[0]<s[3]+s[5] and s[1]!=8)
for fn in sorted(set(fn for fn,line in new['observed_sme_sve'])):
 addr,size,off=symbols[fn];adrp,load,branch=struct.unpack_from('<III',b,off)
 assert adrp&0x9f00001f==0x9000000e and load&0xffc003ff==0x394001ce
 imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2);imm=imm-(1<<21) if imm&(1<<20) else imm
 assert (addr&~4095)+(imm<<12)+((load>>10)&0xfff)==flag[0]
 assert branch&0xff00001f==0x3400000e
 jump=(branch>>5)&0x7ffff;jump=jump-(1<<19) if jump&(1<<18) else jump
 target=addr+8+(jump<<2);assert struct.unpack_from('<I',b,off+target-addr)[0]==0xd65f03c0
 assert addr+12<=target<addr+size
 for f,line in new['observed_sme_sve']:
  if f==fn:assert addr+12<=int(line.split(':')[0],16)<addr+size and int(line.split(':')[0],16)!=target
 proof.append(dict(function=fn,flag_address=hex(flag[0]),zero_flag=True,branch_to_ret=hex(target),inherited_instruction_bytes_identical=True))
link=json.loads((p/'relink-receipt.json').read_text());assert len(link['objects'])==8
for r in link['objects']:
 path=Path(r['object'].replace('/mnt/v/','V:/'));assert sha(path)==r['sha256'] and r['source_sha256']==r['blob_sha256']
assert sha(p/'unwind-dw2.o')==link['unwind_sha256']=='8b7b6f2d815037b77f57807b8773ccc2e025a2477e9d4c75fbb704665139026b'
export=bytearray((p/'unwind-dw2.o').read_bytes());table=struct.unpack_from('<Q',export,40)[0];stride,count=struct.unpack_from('<HH',export,58)
for i in range(count):
 s=struct.unpack_from('<IIQQQQIIQQ',export,table+i*stride)
 if s[1]==2:
  for pos in range(s[4],s[4]+s[5],s[9]):export[pos+5]&=~3
assert bytes(export)==(p/'unwind-qemu-exported.o').read_bytes(), 'QEMU object must differ only in symbol visibility'
swap=symbols['rex_fiber_swap'];assert b[swap[2]:swap[2]+swap[1]]==(p/'inputs/fiber-text.bin').read_bytes()[:swap[1]], 'Reuse QEMU only for identical swap bytes'
assert sha(p/'t2905-relinked.elf')==link['elf_sha256']
maptext=(p/'t2905-relinked.map').read_text();assert str('/mnt/v/masseffect/me1-sw2/out/t2905/unwind-dw2.o') in maptext and 'libgcc.a(unwind-dw2.o)' not in maptext
assert 'RESULT: PASS' in (p/'check_nro-final.log').read_text()
assert 'PASS throw/catch 42' in (p/'exception-qemu.log').read_text() and 'PASS actual Switch rex_fiber_swap' in (p/'qemu-repeat.log').read_text()
receipt=dict(task='T2905',status='TECHNICAL_GATES_PASS_FOR_REVIEW_NOT_PHYSICALLY_TESTED',objects=link['objects'],unwind_sha256=link['unwind_sha256'],artifacts=[dict(path='out/t2905/'+name,sha256=sha(p/name),bytes=(p/name).stat().st_size) for name in ['t2905-unwind-abort.elf','t2905-unwind-abort.nro','t2905-relinked.map']],check_nro='PASS',isa=dict(prohibited=0,unwinder_cntd_before=5,unwinder_cntd_after=0,remaining_guarded_sme=len(new['observed_sme_sve']),guard_proof=proof),qemu=dict(exceptions='PASS, throw/catch and one destructor on each of two threads; ELF visibility-only export adaptation, Linux FDE lookup',threads='PASS 1000 roundtrips x2; no physical/Horizon validation'),logs=['out/t2905/check_nro-final.log','out/t2905/isa-final.json','out/t2905/exception-qemu.log','out/t2905/qemu-repeat.log'],physical_execution=False,ftp_connections=0,limits=['Standalone runtime checks and Vulkan offscreen transfer only; no game boot, game renderer correctness or Eden Prime measurement','Inherited SDK/platform archives conserved by hash; no new global source-to-object provenance claim','SD log path remains sdmc:/switch/t2889-probe.log; old probe opens it but does not explicitly fail when SD fopen fails','No disc path received; hash default.xex first when supplied'])
(p/'final-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS: 8 objects/hash bindings, selected unwinder, check_nro, 5 unwinder CNTD removed; remaining 20 SME instructions identically guarded by readonly zero flag and branch to ret')
