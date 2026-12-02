"""Conserve source/fixture identities and inspect immutable object delta without mutation."""
import hashlib,json,re,struct,subprocess
from pathlib import Path
from transform import SEARCH
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/indirect-hash';B=R/'out/night-20261201/indirect-counter';T=Path('/tmp/me1-build/t1781')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
s=(O/'dispatch_gen.c').read_text();restored=s.replace(SEARCH,'');restored=re.sub(r'static const uint32_t recomp_dispatch_index\[262144\] = \{\n.*?\};\n','',restored,flags=re.S)
assert restored==(B/'dispatch_gen_patched.c').read_text()
# ELF section identities: inspect bytes, never objcopy the input.
def sections(p):
 b=p.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]]
 return b,{names[s[0]:].split(b'\0')[0].decode():s for s in ss}
b,old=sections(B/'dispatch_gen.o');c,new=sections(O/'dispatch_gen.o')
for n in ('.init_array','.fini_array','.tdata','.tbss'):
 assert n not in new and n not in old
# Existing row relocation payload remains exactly the same (indices/targets unchanged).
for n in old:
 if n.startswith(('.data.rel.ro',' .rela.data.rel.ro')) and old[n][1]!=8:
  x,y=old[n],new[n];assert b[x[4]:x[4]+x[5]]==c[y[4]:y[4]+y[5]],n
def relrows(buf,secs):
 st=secs['.symtab'];nt=secs['.strtab'];strings=buf[nt[4]:nt[4]+nt[5]];rel=secs['.rela.data.rel.ro'];out=[]
 for off,info,add in struct.iter_unpack('<QQq',buf[rel[4]:rel[4]+rel[5]]):
  no=struct.unpack_from('<I',buf,st[4]+(info>>32)*st[9])[0];name=strings[no:strings.index(0,no)].decode();out.append((off,info&0xffffffff,name,add))
 return out
rels=relrows(b,old);assert len(rels)==75320 and rels==relrows(c,new)
# The private table has no relocations and preserves the exact recipe payload.
st=new['.symtab'];nt=new['.strtab'];strings=c[nt[4]:nt[4]+nt[5]];found=False
for pos in range(st[4],st[4]+st[5],st[9]):
 no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',c,pos)
 if strings[no:strings.index(0,no)]==b'recomp_dispatch_index':
  sec=new['.rodata'];assert size==1048576 and info>>4==0
  payload=c[sec[4]+val:sec[4]+val+size]
  assert hashlib.sha256(payload).hexdigest()=='52cc7702bd0d60a2dc3b0216541067b6db7f4cb3f0b39370ce6aaa2d8e31c5b5';found=True
assert found
summary=dict(source_reversible_exact=True,row_relocations_preserved=75320,compiled_index_payload_exact=True,no_new_initializers_or_TLS=True,sections_before={n:s[5] for n,s in old.items() if s[2]&2},sections_after={n:s[5] for n,s in new.items() if s[2]&2},before_bytes=len(b),after_bytes=len(c))
# Preserve every actual bank source fixture outside ephemeral /tmp.
for name in ('synthetic.c','forced-fallback.c'): (O/name).write_bytes((T/name).read_bytes())
fixtures=[B/n for n in ('stubs.S','cache-adapted.c','cache-fixture.S','routes-adapted.c','routes-fixture.S','bare_dispatch_guest.S','guest_context_asm.h')]
report=read(O/'results.json');report['bank_input_hashes']={str(p.relative_to(R)):sha(p) for p in fixtures};report['bank_input_hashes'].update({str(p):sha(p) for p in Path(__file__).parent.glob('*') if p.is_file()})
report['local_costs']={n:(O/n).read_text().splitlines()[0] for n in ('counter-qemu.log','counter-ubsan.log','counter-asan.log','counter-tsan.log')}
report['object_delta']=summary
report['evidence_sha256']={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name not in ('results.json','compose-recipe.json')}
(O/'results.json').write_text(json.dumps(report,indent=2)+'\n')
r=read(O/'compose-recipe.json');r['results_sha256']=sha(O/'results.json');r['object_delta']=summary;r['parent_verification']='out/night-20261201/N02-indirect-counter/verification.json';r['parent_verification_sha256']=sha(R/r['parent_verification']);r['pending_delivery_gates']=['Clean link and check_nro on composed candidate','Independent final ISA/startup/wrapper/provenance review','Physical N02 versus 1b paired measurement']
(O/'compose-recipe.json').write_text(json.dumps(r,indent=2)+'\n')
print('FINALIZED',summary['after_bytes']-summary['before_bytes'],'object bytes added')
