from pathlib import Path
import json,array,hashlib
root=Path.home()/'e3-t5-f952-20261123';m=json.loads((root/'capture/manifest-ext4.json').read_text());out=root/'capture/target-raw-stats.json';reports=[]
for addr in [0x55c20000,0x56420000]:
 size=1920*1088*4;r=next(r for r in m['ranges'] if r['guest']<=addr and addr+size<=r['guest']+r['size'])
 with Path(m['capture']).open('rb') as f:f.seek(r['file_offset']+addr-r['guest']);b=f.read(size)
 words=array.array('I');words.frombytes(b)
 reports.append(dict(guest=hex(addr),bytes=size,sha256=hashlib.sha256(b).hexdigest(),nonzero_rgb_words=sum((v&0xffffff)!=0 for v in words),nonzero_words=sum(v!=0 for v in words),scope='raw captured 32-bit storage words including padded rows; not a detiled image or proof of write activity'))
out.write_text(json.dumps(reports,indent=2));print(json.dumps(reports))
