"""Full final-image ISA coverage plus changed input and NRO binding; no ancestry assumption."""
from pathlib import Path
import subprocess,json,hashlib,struct,sys,collections
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3027';D=R/'out/t3024';T=Path('/tmp/me1-build/t3027');T.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();dump=lambda n,x:(O/n).write_text(json.dumps(x,indent=2)+'\n')
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
elf=D/'switch-nx2.elf';nro=D/'T3024-calibration.nro';audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
expected=json.loads((D/'verification.json').read_text())['artifacts']
for n,r in expected.items():assert sha(D/n)==r['sha256'],n
identity=json.loads((D/'identity.json').read_text());baseline=json.loads((R/'out/t2766/identity.json').read_text());selection=identity['selected'];same=[];changed=[]
for p,h in selection.items():
 assert sha(Path(p))==h,p
 (same if baseline['selected'].get(p)==h else changed).append(dict(path=p,sha256=h))
loads={l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
assert loads==set(selection),(loads-set(selection),set(selection)-loads)
assert len(changed)==1 and changed[0]['path']==str(D/'lift_calibration.o')
prior=json.loads((R/'out/t2766/isa/receipt.json').read_text());covered=[]
for row in prior['objects']:
 assert selection[row['object']]==row['sha256'];covered.append(row['object'])
dump('input-coverage.json',dict(identical_to_T2766=same,changed=changed,explicit_T2766_ISA=covered,other_retained_inputs_policy='Full final executable image scanned afresh, no inherited ISA PASS assumed.'))
for f,label in [(D/'lift_calibration.o','changed-input'),(D/'lift_calibration-linked.o','changed-linked')]:
 p=subprocess.run(['python3',str(audit),str(f),str(O/(label+'.json'))],capture_output=True,text=True);(O/(label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0
 r=json.loads((O/(label+'.json')).read_text());assert not r['prohibited'] and not r['observed_sme_sve']
# Full raw sweep complements mapping-symbol-aware objdump, using accredited masks.
b,ss,syms,ph=read(elf);sections=[];hits=[];counts=collections.Counter()
for name,s in ss.items():
 if not s[2]&4:continue
 assert s[5]%4==0;sections.append(dict(name=name,bytes=s[5],words=s[5]//4))
 for i,(word,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
  if (word&0xffffffe0)==0x04e0e3e0 or word in (0xd503447f,0xd503467f,0x04305a10) or (word&0xfffffff0)==0xe1206200 or (word&0xffffffe0) in (0xd53bd040,0xd53be040,0xd53b4240,0xd53bd0a0) or word==0xd500401f:
   counts[hex(word)]+=1
   if word!=0xd500401f:hits.append(dict(address=hex(s[3]+i*4),word=hex(word)))
dump('raw-word-scan.json',dict(sections=sections,words=sum(s['words']for s in sections),pattern_counts=counts,hits=hits))
# Symbols are decoded directly to avoid dependence on helper's symbol tuple conventions.
h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);shoff=h[6];shsize,shnum,shstr=h[11:14];sts=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*shsize)for i in range(shnum)];symbols={}
for s in sts:
 if s[1]!=2:continue
 st=sts[s[6]];strings=b[st[4]:st[4]+st[5]]
 for off in range(s[4],s[4]+s[5],s[9]):
  n,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off)
  if n:symbols[strings[n:strings.index(0,n)].decode()]=(val,size,idx)
def bytesat(addr,n):
 for s in sts:
  if s[1]!=8 and s[3]<=addr and addr+n<=s[3]+s[5]:return b[s[4]+addr-s[3]:s[4]+addr-s[3]+n]
 raise AssertionError(hex(addr))
guard=symbols['__aarch64_have_sme'][0];assert bytesat(guard,1)==b'\0';seg=next(p for p in ph if p[0]==1 and p[3]<=guard<p[3]+p[6]);assert seg[1]==4
proof=[]
for sym in ['__arm_za_disable','__arm_tpidr2_save']:
 addr,size,_=symbols[sym];adrp,ldrb,cbz=struct.unpack('<III',bytesat(addr,12));assert adrp&0x9f00001f==0x9000000e and ldrb&0xffc003ff==0x394001ce and cbz&0xff00001f==0x3400000e
 imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2);imm=imm-(1<<21)if imm&(1<<20)else imm;loaded=(addr&~4095)+(imm<<12)+((ldrb>>10)&4095);assert loaded==guard
 offset=(cbz>>5)&0x7ffff;offset=offset-(1<<19)if offset&(1<<18)else offset;target=addr+8+offset*4;assert bytesat(target,4)==struct.pack('<I',0xd65f03c0);proof.append(dict(symbol=sym,guard=guard,branch_to_ret=target))
dump('guards.json',dict(readonly_zero=True,proofs=proof))
# Repackage to task-owned temporary storage and require exact NRO identity.
n=nro.read_bytes();size=struct.unpack_from('<I',n,0x18)[0];assert n[size:size+4]==b'ASET';assets=struct.unpack_from('<IIQQQQQQ',n,size);assert assets[3]==assets[7]==0 and assets[5]==16384
(T/'nacp').write_bytes(n[size+assets[4]:size+assets[4]+assets[5]])
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(elf),str(T/'repacked.nro'),'--nacp='+str(T/'nacp')],check=True);assert sha(T/'repacked.nro')==sha(nro)
dump('local-checks.json',dict(status='PASS',artifacts=expected,loads=len(loads),inherited_identical=len(same),changed=len(changed),raw_words=sum(s['words']for s in sections),nro_repack_exact=True,auditor_sha256=sha(audit)))
print('PASS census/raw scan/guards/repackage; full-final.json verdict pending')
