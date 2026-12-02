from pathlib import Path
import struct,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/L01-renderer-lab'
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns);read=ns['read']
for tag,p in [('base',R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf'),('candidate',O/'L01-renderer-lab-ME1-nx2.elf')]:
 b,ss,syms,ph=read(p);s=ss['.tdata'];raw=b[s[4]:s[4]+s[5]];print(tag,'tdata',s,'TLS ph',[x for x in ph if x[0]==7]);print('TLS symbols',[(k,v) for k,v in syms.items() if v[0]&15==6][:12]);
 if tag=='base':base=raw
 else:
  ds=[i for i,(x,y) in enumerate(zip(base,raw)) if x!=y];print('DIFF',len(ds),ds[:150]);print('words',[(i,hex(struct.unpack_from('<Q',base,i)[0]),hex(struct.unpack_from('<Q',raw,i)[0])) for i in sorted({i//8*8 for i in ds})]);
