from pathlib import Path
import struct as S,mmap,json,hashlib,bisect
r=Path(__file__).parent
class Elf:
 def __init__(self,p):
  self.fd=open(p,'rb');self.b=mmap.mmap(self.fd.fileno(),0,access=mmap.ACCESS_READ);b=self.b;h=S.unpack_from('<16sHHIQQQIHHHHHH',b);self.ph=[S.unpack_from('<IIQQQQQQ',b,h[5]+i*h[9]) for i in range(h[10])];ss=[S.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];ns=ss[h[13]];names=b[ns[4]:ns[4]+ns[5]];self.s={names[x[0]:names.find(b'\0',x[0])].decode():x for x in ss};self.sy={};self.addr={}
  for x in ss:
   if x[1]!=2:continue
   st=ss[x[6]];st=b[st[4]:st[4]+st[5]]
   for off in range(x[4],x[4]+x[5],24):
    z=S.unpack_from('<IBBHQQ',b,off);n=st[z[0]:st.find(b'\0',z[0])].decode();self.sy[n]=z[1:];
    if n and z[3] and (z[1]&15)!=6:self.addr.setdefault(z[4],[]).append((n,z[5]))
  self.keys=sorted(self.addr)
 def sec(self,n):
  x=self.s[n];return b'' if x[1]==8 else self.b[x[4]:x[4]+x[5]]
 def at(self,a,n):
  for x in self.ph:
   if x[0]==1 and x[3]<=a and a+n<=x[3]+x[5]:return self.b[x[2]+a-x[3]:x[2]+a-x[3]+n]
  raise ValueError(hex(a))
 def ident(self,a):
  i=bisect.bisect_right(self.keys,a)-1
  if i<0:return None
  k=self.keys[i];return [(n,a-k) for n,sz in self.addr[k] if a-k<max(sz,1)]
a=Elf(r.parent/'I02-quota-native/I02-quota-native-ME1-nx2.elf');b=Elf(r/'I05-strlen-ME1-nx2.elf');raw=Elf(r/'I05-strlen-ME1.elf');out={}
out['tls_symbols_equal']={k:v for k,v in a.sy.items() if v[0]&15==6}=={k:v for k,v in b.sy.items() if v[0]&15==6}
out['tls_diffs']=[]
for i in range(0,len(a.sec('.tdata')),8):
 x,y=a.sec('.tdata')[i:i+8],b.sec('.tdata')[i:i+8]
 if x!=y:
  x,y=S.unpack('<Q',x)[0],S.unpack('<Q',y)[0];out['tls_diffs'].append({'offset':i,'old':hex(x),'new':hex(y),'old_identity':a.ident(x),'new_identity':b.ident(y)})
out['tls_layout_equal']=all(a.s[n][1:]==b.s[n][1:] for n in ['.tdata','.tbss','.main.tls'])
out['initializers_equal']={n:a.sec(n)==b.sec(n) for n in ['.init_array','.fini_array']};out['constructors_equal']={k:v for k,v in a.sy.items() if k.startswith('_GLOBAL__sub_I_')}=={k:v for k,v in b.sy.items() if k.startswith('_GLOBAL__sub_I_')}
out['raw_final_word_diffs']=[]
for base in range(0,len(b.b),1048576):
 if raw.b[base:base+1048576]==b.b[base:base+1048576]:continue
 for i in range(base,min(len(b.b),base+1048576),4):
  if raw.b[i:i+4]!=b.b[i:i+4]:out['raw_final_word_diffs'].append({'file_offset':i,'raw':raw.b[i:i+4].hex(),'final':b.b[i:i+4].hex()})
n=(r/'I05-strlen-ME1.nro').read_bytes();out['nro_segments']=[]
for j,ph in enumerate([x for x in b.ph if x[0]==1]):
 off,sz=S.unpack_from('<II',n,0x20+j*8);x=n[off:off+ph[5]];y=b.b[ph[2]:ph[2]+ph[5]];diff=[i for i in range(len(x)) if x[i]!=y[i]];out['nro_segments'].append({'index':j,'useful_size':ph[5],'nro_size':sz,'diff_count':len(diff),'diff_min':min(diff) if diff else None,'diff_max':max(diff) if diff else None,'padding_zero':not any(n[off+ph[5]:off+sz])})
# RELR slots and pointer differences in relocation-bearing sections
slots=set();cur=0
for (v,) in S.iter_unpack('<Q',b.sec('.relr.dyn')):
 if v&1:
  for k in range(1,64):
   if v&(1<<k):slots.add(cur+(k-1)*8)
  cur+=63*8
 else:slots.add(v);cur=v+8
out['relr_identical']=a.sec('.relr.dyn')==b.sec('.relr.dyn');out['relr_slots']=len(slots);out['pointer_sections']={}
for name in ['.data','.data.rel.ro','.got']:
 x,y=a.sec(name),b.sec(name);bad=[];count=0
 for i in range(0,len(x)-7,8):
  if x[i:i+8]==y[i:i+8]:continue
  count+=1;va=S.unpack_from('<Q',x,i)[0];vb=S.unpack_from('<Q',y,i)[0];ia=a.ident(va);ib=b.ident(vb)
  if a.s[name][3]+i not in slots or not ia or not ib or not set(ia)&set(ib):bad.append({'offset':i,'a':hex(va),'b':hex(vb),'ia':ia,'ib':ib})
 out['pointer_sections'][name]={'changed_words':count,'unresolved':bad[:12],'unresolved_count':len(bad)}
# Row exact mapping and relocation membership
row=b.sy['recomp_dispatch_rows'];cnt=row[4]//16;bad=[]
for i in range(cnt):
 addr=row[3]+i*16;k,t=S.unpack('<QQ',b.at(addr,16));sym=b.sy.get('_fn_0x%x'%k)
 if not sym or sym[3]!=t or addr+8 not in slots:bad.append(i)
out['rows']={'count':cnt,'bad':bad[:10]}
w=json.loads((r/'wrapper-consumers.json').read_text());bad=[];count=0
for target,sites in w['candidate'].items():
 for x in sites:
  site=int(x['site'],16);ins=S.unpack('<I',b.at(site,4))[0];imm=ins&0x3ffffff;imm=imm-(1<<26) if imm&(1<<25) else imm;dest=site+imm*4;count+=1
  if ins&0x7c000000!=0x14000000 or dest!=b.sy[target][3]:bad.append(x)
out['wrappers']={'count':count,'bad':bad}
(r/'review-evidence.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out)[:6000])
