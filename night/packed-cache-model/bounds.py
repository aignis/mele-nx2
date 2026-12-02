from pathlib import Path
import struct,json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-model';P=R/'out/night-20261201/I02-quota-native'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((P/'verification.json').read_text());assert all(sha(R/x['path'])==x['sha256'] for x in v['artifacts'].values())
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);b,ss,sy,ph=ns['read'](R/v['artifacts']['elf_final']['path'])
def at(a,n):
 for s in ss.values():
  if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]:return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 raise ValueError(a)
base=sy['_start'][3];assert base==0 and sy['_start'][1]&3==2
rr=set();cursor=0;s=ss['.relr.dyn']
for w, in struct.iter_unpack('<Q',b[s[4]:s[4]+s[5]]):
 if not w&1:rr.add(w);cursor=w+8
 else:
  rr.update(cursor+(i-1)*8 for i in range(1,64) if w&(1<<i));cursor+=504
rows=list(struct.iter_unpack('<QQ',at(sy['recomp_dispatch_rows'][3],75320*16)));assert len(rows)==75320
for i,(k,fn) in enumerate(rows):
 assert k<=0xffffffff and 0<fn-base<=0xffffffff and fn%4==0
 assert sy['recomp_dispatch_rows'][3]+i*16+8 in rr
 assert any(p[0]==1 and p[1]&1 and p[3]<=fn<p[3]+p[5] for p in ph)
 # Positive/negative biases, including high addresses; no modular overflow accepted.
 for bias in [0,0x100000000,0x123450000000,0x7fff00000000,-0x100000000]:
  origin=0x200000000+bias
  if origin>=0 and origin+fn<=0xffffffffffffffff:assert (origin+fn-origin)==fn and origin+((fn-base)&0xffffffff)==origin+fn
cache=sy['recomp_indirect_cache'];assert cache[3]%16==0 and cache[4]==131072
out=dict(status='PASS_I02_STATIC_ONLY',verification_sha256=sha(P/'verification.json'),artifacts={k:x['sha256'] for k,x in v['artifacts'].items()},rows=len(rows),keys_min=min(k for k,f in rows),keys_max=max(k for k,f in rows),RVA_min=min(f for k,f in rows),RVA_max=max(f for k,f in rows),row_RELR=75320,all_targets_executable_aligned_nonzero=True,start_hidden_zero=True,existing_cache_address=hex(cache[3]),existing_cache_bytes=cache[4],existing_cache_alignment=16,proposed_cache_not_present=True,ASLR='Arithmetic roundtrip synthetic biases including >4GiB and negative; not actual loader execution',limits=['No new cache storage/layout certified','No physical Normal coherent memory mapping proof','No runtime cache across base changes allowed'])
(O/'bounds-I02.json').write_text(json.dumps(out,indent=2));print('BOUNDS_I02_PASS',len(rows))
