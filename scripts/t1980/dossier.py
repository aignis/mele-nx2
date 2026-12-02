import struct,json,pathlib,hashlib
P=pathlib.Path;R=P('/mnt/v/masseffect/me1-sw2');O=R/'out/t1980-f0';T='F0-base133-ME1'
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(p):
 b=p.read_bytes();so=struct.unpack_from('<Q',b,40)[0];sz,n,st=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,so+i*sz) for i in range(n)];t=ss[st];strings=b[t[4]:t[4]+t[5]];sections={strings[s[0]:strings.index(0,s[0])].decode():s for s in ss};po=struct.unpack_from('<Q',b,32)[0];psz,pn=struct.unpack_from('<HH',b,54);ph=[struct.unpack_from('<IIQQQQQQ',b,po+i*psz) for i in range(pn)];sy={}
 for s in ss:
  if s[1]!=2:continue
  q=ss[s[6]];z=b[q[4]:q[4]+q[5]]
  for k in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,k)
   if no and idx:sy[z[no:z.index(0,no)].decode()]=[val,size,info,idx]
 return b,sections,ph,sy
base=R/'out/133-savedata-names-prepared';a,sa,pa,ya=parse(base/'133-savedata-names-ME1-nx2.elf');b,sb,pb,yb=parse(O/(T+'-nx2.elf'));allocated=[]
for name,s in sa.items():
 if not s[2]&2:continue
 t=sb[name];equal=s[1:4]==t[1:4] and s[5]==t[5] and (s[1]==8 or a[s[4]:s[4]+s[5]]==b[t[4]:t[4]+t[5]])
 allocated.append(dict(section=name,equal=equal,baseline_sha256=None if s[1]==8 else sha(a[s[4]:s[4]+s[5]]),candidate_sha256=None if t[1]==8 else sha(b[t[4]:t[4]+t[5]])))
loads=[x for x in pb if x[0]==1];maploads=[x for x in (O/(T+'.map')).read_text().splitlines() if x.startswith('LOAD ')];assert len(maploads)==554;assert pa==pb
constructors={n:v for n,v in yb.items() if n.startswith('_GLOBAL__sub_I')};assert constructors=={n:v for n,v in ya.items() if n.startswith('_GLOBAL__sub_I')}
wrappers={n:v for n,v in yb.items() if n.startswith('__wrap_')};assert wrappers=={n:v for n,v in ya.items() if n.startswith('__wrap_')};assert yb['lift_heap_dispatch'][2]>>4==1
na=(base/'133-savedata-names-ME1.nro').read_bytes();nb=(O/(T+'.nro')).read_bytes();diff=[i for i,(x,y) in enumerate(zip(na,nb)) if x!=y];ranges=[]
for x in diff:
 if ranges and ranges[-1][1]==x:ranges[-1][1]=x+1
 else:ranges.append([x,x+1])
relocs={n:dict(bytes=s[5],sha256=sha(b[s[4]:s[4]+s[5]]),equals133=n in sa and a[sa[n][4]:sa[n][4]+sa[n][5]]==b[s[4]:s[4]+s[5]]) for n,s in sb.items() if s[1] in (4,9)}
r=dict(task='T1980',status='READY_FOR_REVIEW',LOAD_count=len(maploads),ELF_LOAD_segments=len(loads),program_headers_equal133=pa==pb,allocated_sections=allocated,constructors=constructors,wrappers=wrappers,TLS=[x for x in pb if x[0]==7],TLS_equal133=[x for x in pa if x[0]==7]==[x for x in pb if x[0]==7],initializers={n:next(x for x in allocated if x['section']==n) for n in ['.init_array','.fini_array'] if n in sb},heap_strong=yb['lift_heap_dispatch'],relocations=relocs,libgcc=dict(log=(O/'patch-libgcc.log').read_text(),raw_sha256=sha((O/(T+'.elf')).read_bytes()),final_sha256=sha(b)),NRO_differing_bytes=len(diff),NRO_difference_range_count=len(ranges),NRO_difference_ranges_first64=ranges[:64],NRO_difference_ranges_last64=ranges[-64:],identical_nro133=na==nb,review='PENDING',ISA='PENDING',Auditor='PENDING valida la fase contra el plan',Thor='PENDING Normandy')
(O/'startup-dossier.json').write_text(json.dumps(r,indent=2)+'\n');print('554 LOAD; headers TLS constructors wrappers strong heap PASS; NRO different bytes',len(diff),'allocated differences',[x['section'] for x in allocated if not x['equal']])
