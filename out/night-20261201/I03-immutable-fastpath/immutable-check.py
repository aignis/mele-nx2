from pathlib import Path
import struct,json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read'];v=json.loads((O/'verification.json').read_text());pre=json.loads((O/'preflight.json').read_text())
b,ss,sy,ph=read(R/v['artifacts']['elf_final']['path']);p,ps,py,pp=read(R/pre['parent_artifacts']['elf_final']['path'])
def pos(secs,va):
 for s in secs.values():
  if s[1]!=8 and s[3]<=va<s[3]+s[5]:return s[4]+va-s[3]
 raise ValueError(hex(va))
a=sy['recomp_dispatch_index'][3];old=py['recomp_dispatch_index'][3];idx=b[pos(ss,a):pos(ss,a)+1048576];assert idx==p[pos(ps,old):pos(ps,old)+1048576];assert hashlib.sha256(idx).hexdigest()=='52cc7702bd0d60a2dc3b0216541067b6db7f4cb3f0b39370ce6aaa2d8e31c5b5'
slots=struct.unpack('<262144I',idx);assert sorted(x for x in slots if x)==list(range(1,75321))
obj=Path(next(x['after']['path'] for x in pre['substitution'] if x['name']=='dispatch_gen.o'));ob,os,oy,_=read(obj);assert oy['recomp_dispatch_index'][0]>>4==1 and oy['recomp_dispatch_index'][1]&3==2
assert not ss['.rodata'][2]&1
relr=set();s=ss['.relr.dyn'];cursor=0
for word, in struct.iter_unpack('<Q',b[s[4]:s[4]+s[5]]):
 if not word&1:relr.add(word);cursor=word+8
 else:
  for bit in range(1,64):
   if word&(1<<bit):relr.add(cursor+(bit-1)*8)
  cursor+=63*8
base=sy['recomp_dispatch_rows'][3];parentbase=py['recomp_dispatch_rows'][3]
for i in range(75320):
 va=base+i*16;k,fn=struct.unpack_from('<QQ',b,pos(ss,va));oldk=struct.unpack_from('<Q',p,pos(ps,parentbase+i*16))[0];assert k==oldk and va+8 in relr and any(h[0]==1 and h[1]&1 and h[3]<=fn<h[3]+h[5] for h in ph)
# Decode actual linked ADRP+ADD pairs; both entries must resolve the index and rows twice.
references={}
for name in ['_recomp_indirect_call','_recomp_indirect_jump']:
 start=sy[name][3];off=pos(ss,start);refs=[]
 for d in range(0,512,4):
  x,y=struct.unpack_from('<II',b,off+d)
  if x&0x9f00001f==0x90000001 and y&0xffc003ff==0x91000021:
   imm=((x>>29)&3)|(((x>>5)&0x7ffff)<<2);imm=imm-(1<<21) if imm&(1<<20) else imm;target=((start+d)&~4095)+(imm<<12)+((y>>10)&4095);refs.append(target)
 assert a in refs and base in refs,(name,list(map(hex,refs)));references[name]=list(map(hex,refs))
result=dict(status='PASS_STATIC_IMMUTABLE_BINDING',elf_sha256=v['artifacts']['elf_final']['sha256'],index_sha256=hashlib.sha256(idx).hexdigest(),index_equal_I02=True,index_mapping_rows=75320,object_index_global_hidden=True,rows_keys_equal_I02=True,row_fn_RELR_executable_count=75320,linked_probe_references=references,limits=['Static relocated addends; not observed runtime pointers','Final independent review/ISA and physical behavior pending'])
(O/'immutable-binding.json').write_text(json.dumps(result,indent=2));v['checks']['immutable_binding']='PASS_STATIC';v['immutable_binding']='immutable-binding.json';(O/'verification.json').write_text(json.dumps(v,indent=2));print(result['status'])
