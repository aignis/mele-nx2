from pathlib import Path
import struct,re,json,subprocess,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/126-real-profile-load/consumer');O.mkdir(exist_ok=True)
image=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin');b=image.read_bytes();assert hashlib.sha256(b).hexdigest()=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
imports={'Search':0x1cf5e00,'Read':0x1cf5f90,'Mount2':0x1cf6030,'Open':0x1cf6040}
calls={k:[] for k in imports}
for m in re.finditer(b'\xe8',b[:0x1cf0000]):
 i=m.start();target=i+5+struct.unpack_from('<i',b,i+1)[0]
 for k,v in imports.items():
  if target==v:calls[k].append(hex(i))
strings=[]
for m in re.finditer('GamerProfile'.encode('utf-16le'),b):
 i=m.start();start=i
 while start>=2 and b[start-2:start]!=b'\0\0':start-=2
 end=i
 while end+2<=len(b) and b[end:end+2]!=b'\0\0':end+=2
 text=b[start:end].decode('utf-16le',errors='replace')
 if len(text)<350:strings.append(dict(address=hex(start),text=text))
# RIP LEA xrefs, including REX prefixes. Independent of instruction alignments;
# candidate references are then checked with objdump.
xrefs=[];targets={int(s['address'],16) for s in strings}
for m in re.finditer(rb'[\x48-\x4f]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]',b[:0x1cf0000]):
 i=m.start();target=i+7+struct.unpack_from('<i',b,i+3)[0]
 if target in targets:xrefs.append(dict(instruction=hex(i),target=hex(target)))
result=dict(image=str(image),calls=calls,strings=strings,xrefs=xrefs)
(O/'scan.json').write_text(json.dumps(result,indent=2));print('calls',calls);print('short strings',[s for s in strings if len(s['text'])<85]);print('xrefs',xrefs)
