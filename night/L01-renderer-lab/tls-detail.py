exec((__import__('pathlib').Path(__file__).parent/'tls-inspect.py').read_text().split('for tag,p in')[0])
import mmap
src=(R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0].replace('b=p.read_bytes();','f=p.open("rb"); b=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);')
ns={'mmap':mmap};exec(src,ns);read=ns['read']
for tag,p in [('base',R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf'),('candidate',O/'L01-renderer-lab-ME1-nx2.elf')]:
 b,ss,syms,ph=read(p);s=ss['.tdata'];print(tag)
 for off in [7520,7536,7544,7552]:
  val=struct.unpack_from('<Q',b,s[4]+off)[0];near=sorted([(v[3],k,v) for k,v in syms.items() if v[0]&15!=6 and v[3]<=val and v[3]])[-4:];owners=[(k,v) for k,v in syms.items() if v[0]&15==6 and v[3]<=off<v[3]+v[4]];print(off,hex(val),'owners',owners,'targets',near)
 print('reloc sections',[(k,v[5],v[9]) for k,v in ss.items() if v[1] in [4,9,19]])

