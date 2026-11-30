"""Read effective linked import table directly from the selected NRO ELF.
Run again on final 113 ELF; never reuse names from an unverified source tree.
"""
import struct,subprocess,json,hashlib,argparse
from pathlib import Path
def dictionary(elf):
 elf=Path(elf);b=elf.read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
 phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54);segments=[]
 for i in range(n):
  typ,flags,off,va,pa,fs,ms,align=struct.unpack_from('<II6Q',b,phoff+i*ents)
  if typ==1:segments.append((va,va+fs,off))
 def read(va,n):
  for lo,hi,off in segments:
   if lo<=va and va+n<=hi:return b[off+va-lo:off+va-lo+n]
  raise ValueError('unmapped ELF address '+hex(va))
 def string(va):
  if not va:return None
  out=bytearray()
  for i in range(4096):
   x=read(va+i,1)
   if x==b'\0':return out.decode('utf-8')
   out+=x
  raise ValueError('unterminated string')
 symbols={}
 for line in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','--defined-only',str(elf)],text=True).splitlines():
  z=line.split()
  if len(z)==3:symbols[z[2]]=int(z[0],16)
 count=struct.unpack('<Q',read(symbols['me1_import_map_count'],8))[0];rows=[]
 for i in range(count):
  v=struct.unpack('<QQII4Q',read(symbols['me1_import_map']+i*56,56));rows.append(dict(site=v[0],slot=v[1],symbol=v[2],binding=v[3],nid=string(v[4]),symbol_name=string(v[5]),resolved_name=string(v[6]),emitted_shim=string(v[7])))
 return dict(elf_sha256=hashlib.sha256(b).hexdigest(),imports=rows,identity='site is guest u64; runtime shim is opaque unless relocation base is separately known')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('elf');p.add_argument('--out',required=True);a=p.parse_args();d=dictionary(a.elf);Path(a.out).write_text(json.dumps(d,indent=2)+'\n');print('PASS imports',len(d['imports']))
