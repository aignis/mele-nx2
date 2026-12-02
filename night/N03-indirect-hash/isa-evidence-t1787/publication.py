"""Frozen preflight identity and final row publication supplemental gate."""
import hashlib,json,struct
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N03-indirect-hash';E=O/'isa-evidence-t1787'
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def resolve(p):return Path(p) if p.startswith('/') else R/p
pf=read(O/'preflight.json')
for key in ['recipe','frozen_inputs','link_command','corpus_response','expected_ordered_LOAD']:
 x=pf[key];assert sha(resolve(x['path']))==x['sha256']
for x in pf['parent_evidence']+pf['reusable_producer_evidence']+pf['tool_identities']:assert sha(resolve(x['path']))==x['sha256']
v=read(O/'verification.json');elf=resolve(v['artifacts']['elf_final']['path']);assert sha(elf)==v['artifacts']['elf_final']['sha256']
b=elf.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];segs=[struct.unpack_from('<IIQQQQQQ',b,h[5]+i*h[9]) for i in range(h[10])]
syms={}
for s in ss:
 if s[1]!=2:continue
 st=ss[s[6]];strings=b[st[4]:st[4]+st[5]]
 for off in range(s[4],s[4]+s[5],s[9]):
  no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off)
  if no:syms[strings[no:strings.index(0,no)].decode()]=(val,size,idx)
a=syms['recomp_dispatch_rows'][0];expected={a+16*i+8 for i in range(75320)};relocated=set()
for s in ss:
 if s[1]==19:
  cursor=0
  for (word,) in struct.iter_unpack('<Q',b[s[4]:s[4]+s[5]]):
   if not word&1:relocated.add(word);cursor=word+8
   else:
    for i in range(63):
     if word&(1<<(i+1)):relocated.add(cursor+8*i)
    cursor+=63*8
assert expected<=relocated
for name,(addr,size,idx) in syms.items():
 if name.startswith('_fn_0x'):assert any(p[0]==1 and p[1]&1 and p[3]<=addr<p[3]+p[5] for p in segs),name
out=dict(status='PASS',preflight_sha256=sha(O/'preflight.json'),elf_sha256=sha(elf),row_fn_slots_in_RELR=75320,translated_target_symbols_in_executable_segments=True,limits=['Static relocation publication; no physical execution or arbitrary-alias writer proof'])
(E/'publication-binding.json').write_text(json.dumps(out,indent=2)+'\n');print('SUPPLEMENTAL_PASS')
