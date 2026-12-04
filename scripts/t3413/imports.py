"""Resolve selected import records and retain bounded provenance evidence."""
import struct,json,hashlib,subprocess,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3413';p=R/'out/t1958-rebuild/objects/runtime/import_map.o';b=p.read_bytes();e=struct.unpack_from('<Q',b,40)[0];n=struct.unpack_from('<H',b,60)[0];sh=[struct.unpack_from('<IIQQQQIIQQ',b,e+i*64) for i in range(n)];st=sh[struct.unpack_from('<H',b,62)[0]];names=b[st[4]:st[4]+st[5]];name=lambda s:names[s[0]:].split(b'\0')[0].decode();sec={name(s):s for s in sh};data=sec['.data.rel.ro.local'];raw=b[data[4]:data[4]+data[5]];strings=sec['.rodata.str1.8'];ss=b[strings[4]:strings[4]+strings[5]]
rel=subprocess.check_output(['aarch64-linux-gnu-objdump','-r','-j','.data.rel.ro.local',str(p)],text=True);rels={int(m[1],16):int(m[2] or '0',16) for m in re.finditer(r'(?m)^([0-9a-f]+) R_AARCH64_ABS64\s+\.rodata.str1.8(?:\+0x([0-9a-f]+))?',rel)};rows=[]
for addr in [0x1cf4a70,0x1cf6990,0x1cf4a50,0x1cf4980,0x1cf4aa0,0x1cf4990,0x1cf50d0]:
 pos=raw.find(struct.pack('<Q',addr));assert pos>=0
 start=pos-pos%56
 vals=struct.unpack_from('<7Q',raw,start);texts={str(i):ss[rels[start+8*i]:].split(b'\0')[0].decode() for i in range(7) if start+8*i in rels}
 rows.append(dict(guest_entry=hex(addr),record_offset=start,values=[hex(x) for x in vals],strings=texts))
sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];assert hashlib.sha256(b).hexdigest()==sel[str(p)]
(O/'imports.json').write_text(json.dumps(dict(object=str(p),sha256=hashlib.sha256(b).hexdigest(),records=rows),indent=2)+'\n')
for row in rows:print(row['guest_entry'],row['strings'])
