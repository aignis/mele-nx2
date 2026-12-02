"""Final I02 dispatch-ASM relocation binding and verdict; requires completed scan/binding."""
from pathlib import Path
import json,struct,hashlib,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I05-strlen';I=R/'out/night-20261201/I02-quota-native';E=O/'isa-evidence-t1843'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def readj(p):return json.loads(Path(p).read_text('utf-8-sig'))
def put(n,x):(E/n).write_text(json.dumps(x,indent=2))
v=readj(O/'verification.json');vh=sha(O/'verification.json');assert v['checks']['clean_link']==v['checks']['check_nro']=='PASS'
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
for x in v['artifacts'].values():assert sha(R/x['path'])==x['sha256']
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
b,secs,syms,ph=read(R/v['artifacts']['elf_final']['path']);pf=readj(O/'preflight.json');obj=Path(next(x['path'] for x in readj(O/'frozen-inputs.json') if Path(x['path']).name=='bare_dispatch_guest.o'));ob,osecs,osyms,_=read(obj)
assert sha(obj)==readj(I/'isa.json')['linked_quota_dispatch']['object_sha256']
# Whole selected .text starts at CALL, then contains JMP. Compare all bytes after all relocations.
text=osecs['.text'];patched=bytearray(ob[text[4]:text[4]+text[5]]);base=syms['_recomp_indirect_call'][3];rel=osecs['.rela.text'];off=struct.unpack_from('<Q',ob,40)[0];ss=[struct.unpack_from('<IIQQQQIIQQ',ob,off+64*i) for i in range(struct.unpack_from('<H',ob,60)[0])];st=ss[rel[6]];z=ss[st[6]];strings=ob[z[4]:z[4]+z[5]];relocs=[]
def at(va,n):
 for s in secs.values():
  if s[1]!=8 and s[3]<=va and va+n<=s[3]+s[5]:return b[s[4]+va-s[3]:s[4]+va-s[3]+n]
 raise ValueError(hex(va))
for pos,info,addend in struct.iter_unpack('<QQq',ob[rel[4]:rel[4]+rel[5]]):
 no,_,_,idx,val,_=struct.unpack_from('<IBBHQQ',ob,st[4]+(info>>32)*24);name=strings[no:strings.index(0,no)].decode();kind=info&0xffffffff
 target=syms[name][3]+addend;pc=base+pos;w=struct.unpack_from('<I',patched,pos)[0]
 if kind==275:
  delta=(target>>12)-(pc>>12);assert -(1<<20)<=delta<(1<<20);imm=delta&0x1fffff;w=(w&~0x60ffffe0)|((imm&3)<<29)|((imm>>2)<<5)
 elif kind==277:w=(w&~0x003ffc00)|((target&4095)<<10)
 elif kind in [282,283]:
  delta=target-pc;assert delta%4==0 and -(1<<27)<=delta<(1<<27);w=(w&~0x03ffffff)|((delta>>2)&0x03ffffff)
 elif kind in [549,551]:
  target+=16 # AArch64 TLS ABI TCB size, matches production guest_context / libnx TP.
  assert 0<=target<(1<<24)
  imm=(target>>12) if kind==549 else target&4095;w=(w&~0x003ffc00)|(imm<<10)
 else:raise AssertionError(kind)
 struct.pack_into('<I',patched,pos,w);relocs.append(dict(offset=hex(pos),type=kind,symbol=name,target=hex(target)))
assert len(relocs)==32 and sum(x['type'] in [549,551] for x in relocs)==8
assert bytes(patched)==at(base,len(patched))
assert syms['_recomp_indirect_jump'][3]-base==osyms['_recomp_indirect_jump'][3]
put('linked-quota-dispatch.json',dict(status='PASS',entry=hex(base),bytes=len(patched),all_relocated_bytes_equal=True,relocations=relocs,TLS_abi_TCB_bytes=16,object_sha256=sha(obj)))
