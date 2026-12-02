from pathlib import Path
import struct,json,hashlib,subprocess,shutil,re,collections
R=Path('/mnt/v/masseffect/me1-sw2');src=R/'out/night-20261201/C-profiler-on133';out=src/'isa-evidence-t1929'
out.mkdir(exist_ok=True)

def dump(n,v):(out/n).write_text(json.dumps(v,indent=2))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((src/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];nro=R/v['artifacts']['nro']['path']
before={k:sha(R/x['path']) for k,x in v['artifacts'].items()}
assert all(before[k]==x['sha256'] for k,x in v['artifacts'].items())
assert before['nro']=='e0526d1fb541a3c3d8ba5a3e274096586ac8e5f9b351b5f55937eef8bf69796e'
auditor=R/'out/133-savedata-names-isa/audit.py'
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
with (out/'full-elf.log').open('w') as f:subprocess.run(['python3',str(auditor),str(elf),str(out/'isa.json')],stdout=f,stderr=subprocess.STDOUT,check=True)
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
coverage=[]; counts=collections.Counter(); hits=[]
# Reproduce the accredited raw sweep patterns, with explicit cntd mask and forbidden system-register words.
for s in sections:
 if not s[2]&4: continue
 assert s[5]%4==0
 coverage.append(dict(name=name(s),bytes=s[5],words=s[5]//4,aligned=True))
 for i,(w,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
  if (w&0xffffffe0)==0x04e0e3e0 or w in (0xd503447f,0xd503467f,0x04305a10) or (w&0xfffffff0)==0xe1206200 or (w&0xffffffe0) in (0xd53bd040,0xd53be040,0xd53b4240,0xd53bd0a0) or w==0xd500401f:
   counts[hex(w)]+=1
   if w!=0xd500401f: hits.append(dict(address=hex(s[3]+i*4),word=hex(w)))
audit=json.loads((out/'isa.json').read_text()); cov=dict(sections=coverage,expected_words=sum(s['words'] for s in coverage),decoded_instruction_words=audit['decoded_words'],raw_all_executable_words=sum(s['words'] for s in coverage),full_disassembly_no_filters=True,note='Raw sweep includes embedded data; disassembly follows ELF mapping symbols.')
dump('coverage.json',cov); dump('raw-word-scan.json',dict(words=cov['expected_words'],pattern_counts=counts,hits=hits))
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
assert not audit['prohibited'] and len(audit['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in audit['observed_sme_sve'])
assert counts['0x4e0e3f0']==1 and sum(v for k,v in counts.items() if int(k,16)&0xffffffe0==0x04e0e3e0)==1

dump('guards.json',dict(readonly_zero=True,address=hex(guardaddr),proofs=proof));print('FULL_ELF_AND_GUARDS_PASS',flush=True)
