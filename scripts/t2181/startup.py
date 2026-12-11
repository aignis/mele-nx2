import struct,json,pathlib,hashlib
P=pathlib.Path;R=P('/mnt/v/masseffect/me1-sw2');O=R/'out/t2181-f2';T='F2-sinBucket-ME1'
def parse(p):
 b=p.read_bytes();so=struct.unpack_from('<Q',b,40)[0];sz,n,st=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,so+i*sz) for i in range(n)];t=ss[st];strings=b[t[4]:t[4]+t[5]];sections={strings[s[0]:strings.index(0,s[0])].decode():s for s in ss};po=struct.unpack_from('<Q',b,32)[0];psz,pn=struct.unpack_from('<HH',b,54);ph=[struct.unpack_from('<IIQQQQQQ',b,po+i*psz) for i in range(pn)];sy={}
 for s in ss:
  if s[1]!=2:continue
  q=ss[s[6]];z=b[q[4]:q[4]+q[5]]
  for k in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,k)
   if no and idx:sy[z[no:z.index(0,no)].decode()]=[val,size,info,idx]
 return b,sections,ph,sy
a,sa,pa,ya=parse(R/'out/t2033-f1/F1-runtime-ME1-nx2.elf');b,sb,pb,yb=parse(O/(T+'-nx2.elf'))
loads=[x for x in pb if x[0]==1];maploads=[x for x in (O/(T+'.map')).read_text().splitlines() if x.startswith('LOAD ')];assert len(maploads)==554;assert len(loads)==3
ctors=lambda y:sorted(n for n in y if n.startswith('_GLOBAL__sub_I'))
wraps=lambda y:sorted(n for n in y if n.startswith('__wrap_'))
assert wraps(ya)==wraps(yb);assert yb['lift_heap_dispatch'][2]>>4==1
result=dict(task='T2181',status='PASS_STRUCTURAL_STARTUP',map_LOAD_lines=len(maploads),ELF_PT_LOAD_segments=len(loads),constructors=ctors(yb),added_constructors=sorted(set(ctors(yb))-set(ctors(ya))),removed_constructors=sorted(set(ctors(ya))-set(ctors(yb))),wrappers=wraps(yb),heap_dispatch_strong=True,ELF_entry=struct.unpack_from('<Q',b,24)[0],NRO_bytes=(O/(T+'.nro')).stat().st_size,scope='Structural startup checks only; executable layout changes intentionally after profiler removal; no physical equivalence or ISA claim')
(O/'startup-dossier.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
