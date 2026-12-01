from pathlib import Path
import struct,json,hashlib
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');B=R/'out/t1553';paths=[Path(x['object']) for x in json.loads((O/'corpus-binding.json').read_text())]+[B/'bounded_native_v2.o'];count=0
for p in paths:
 b=p.read_bytes();off=struct.unpack_from('<Q',b,40)[0];sz,n,ni=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*sz) for i in range(n)];st=ss[ni];names=b[st[4]:st[4]+st[5]];sn=[names[s[0]:names.index(0,s[0])].decode() if s[0] else '' for s in ss]
 for i,s in enumerate(ss):
  if sn[i].startswith(('lift_safe_v2_row.','lift_bounded_v2_tail.','lift_bounded_v2_native.')):assert s[2]&2 and not s[2]&5
  if s[1]==4 and sn[s[7]].startswith(('lift_safe_v2_row.','lift_bounded_v2_tail.','lift_bounded_v2_native.')):
   for at in range(s[4],s[4]+s[5],s[9]):
    loc,info,addend=struct.unpack_from('<QQq',b,at);assert info&0xffffffff==260,(p,sn[i],info&0xffffffff);count+=1
assert count==208110+24863+5213,count
(O/'relocation-audit.json').write_text(json.dumps(dict(objects=len(paths),metadata_relocations=count,type='R_AARCH64_PREL64',absolute_metadata_relocations=0,all_metadata_ro=True),indent=2));print('PASS',count,'relative metadata relocations')
