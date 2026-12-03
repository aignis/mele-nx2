from pathlib import Path
import struct,json,hashlib,subprocess,shutil,re,collections
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--verification',type=Path,required=True);ap.add_argument('--elf',type=Path,required=True);ap.add_argument('--nro',type=Path,required=True);args=ap.parse_args()
R=Path('/mnt/v/masseffect/me1-sw2');src=args.verification.parent;out=src/'isa-evidence-t2334'
out.mkdir(exist_ok=True)

def dump(n,v):(out/n).write_text(json.dumps(v,indent=2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads(args.verification.read_text());elf=args.elf;nro=args.nro
assert v.get('link')=='PASS' and v.get('check_nro')=='PASS_STRUCTURAL','Definitive E2 gates required'
expected={}
for key,value in v['artifacts'].items():
 expected[Path(value.get('path',key)).name]=value['sha256']
before={str(p):sha(p) for p in (elf,nro)}
assert all(before[str(p)]==expected[p.name] for p in (elf,nro)),'Candidate/verification hash mismatch'

auditor=R/'out/133-savedata-names-isa/audit.py'
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
b=elf.read_bytes(); h=struct.unpack_from('<16sHHIQQQIHHHHHH',b); phoff,shoff=h[5],h[6]; phsize,phnum,shsize,shnum,shstr=h[9:14]
sections=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*shsize) for i in range(shnum)]
ns=sections[shstr]; names=b[ns[4]:ns[4]+ns[5]]
def cstr(buf,i): return buf[i:buf.index(0,i)].decode()
def name(s): return cstr(names,s[0])
syms={}
for s in sections:
 if s[1]==2:
  st=sections[s[6]]; strings=b[st[4]:st[4]+st[5]]
  for o in range(s[4],s[4]+s[5],s[9]):
   n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
   if n: syms[cstr(strings,n)]=(val,size,idx)
def bytesat(addr,n):
 for s in sections:
  if s[3]<=addr and addr+n<=s[3]+s[5] and s[1]!=8: return b[s[4]+addr-s[3]:s[4]+addr-s[3]+n]
 raise AssertionError(hex(addr))
guardaddr=syms['__aarch64_have_sme'][0]; assert bytesat(guardaddr,1)==b'\0'
segs=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*phsize) for i in range(phnum)]
seg=next(p for p in segs if p[0]==1 and p[3]<=guardaddr<p[3]+p[6]); assert seg[1]==4
proof=[]
for sym in ('__arm_za_disable','__arm_tpidr2_save'):
 addr,size,_=syms[sym]; words=struct.unpack('<III',bytesat(addr,12)); adrp,ldrb,cbz=words
 assert adrp&0x9f00001f==0x9000000e and ldrb&0xffc003ff==0x394001ce and cbz&0xff00001f==0x3400000e
 imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2); imm=imm-(1<<21) if imm&(1<<20) else imm
 loaded=(addr&~4095)+(imm<<12)+((ldrb>>10)&4095); assert loaded==guardaddr
 offset=(cbz>>5)&0x7ffff; offset=offset-(1<<19) if offset&(1<<18) else offset
 target=addr+8+offset*4; assert bytesat(target,4)==struct.pack('<I',0xd65f03c0)
 proof.append(dict(symbol=sym,entry=hex(addr),guard_address=hex(loaded),branch_to_ret=hex(target)))
 with (out/(sym+'.dis')).open('w') as f: subprocess.run(['/usr/bin/llvm-objdump-19','-d','--start-address='+str(addr),'--stop-address='+str(addr+size),str(elf)],stdout=f,check=True)
dump('guards.json',dict(readonly_zero=True,address=hex(guardaddr),proofs=proof));print('TARGET_GUARDS_PASS_INCREMENTAL',flush=True)

assert before=={str(p):sha(p) for p in (elf,nro)},'Candidate changed during scan'
