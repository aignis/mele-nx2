from pathlib import Path
import json,struct,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I06-packed-cache'
rd=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
v=rd(O/'verification.json');b,ss,sy,ph=read(R/v['artifacts']['elf_final']['path'])
p=sy['recomp_indirect_packed_cache'];old=sy['recomp_indirect_cache'];start=sy['_start']
assert p[0]&15==1 and p[1]&3==2 and p[4]==32768 and p[3]%64==0,p
assert start[0]>>4==1 and start[1]&3==2 and start[3]==0,start
load=lambda a:next(x for x in ph if x[0]==1 and x[3]<=a<x[3]+x[6])
seg=load(p[3]);assert seg==load(old[3]) and seg[1]==6 and load(p[3]+p[4]-1)==seg
assert ss['.bss'][1]==8 and ss['.bss'][8]>=64
rows=rd(O/'row-relocations.json')['rows'];base=sy['recomp_dispatch_rows'][3]
def at(a,n):
 for s in ss.values():
  if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]:return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 raise ValueError(hex(a))
keys=[];rvas=[]
for off,name,add,dest in rows:
 key=struct.unpack('<Q',at(base+off-8,8))[0];rva=dest-start[3]
 assert 0<key<2**32 and 0<rva<2**32 and dest%4==0 and load(dest)[1]&1,(key,dest)
 keys.append(key);rvas.append(rva)
assert len(keys)==75320
rel=rd(O/'isa-evidence-t1856/linked-quota-dispatch.json');payload=[x for x in rel['relocations'] if x['symbol']=='recomp_indirect_packed_cache'];assert len(payload)==8

result=dict(status='PASS',storage_hidden_aligned64=True,payload_bytes=p[4],start_hidden_zero=True,rows=len(keys),keys_full64_range=[min(keys),max(keys)],rva_full64_range=[min(rvas),max(rvas)],executable_aligned_targets=True,payload_relocations=payload)
(O/'isa-evidence-t1856/packed64.json').write_text(json.dumps(result,indent=2))
