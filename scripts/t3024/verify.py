"""Bind every retained core executable section to its final relocated bytes for ISA review."""
from pathlib import Path
import hashlib,json,re,sys
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3024');sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
obj=O/'lift_calibration.o';elf,_,_,ph=read(O/'switch-nx2.elf');raw,ss,_,_=read(obj);patched=bytearray(raw);lines=(O/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
spans=[]
for name,s in ss.items():
 if not s[2]&4 or not s[5] or (str(obj),name) not in kept:continue
 addr,z=kept[(str(obj),name)];assert z==s[5]
 p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);data=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];assert len(data)==z;patched[s[4]:s[4]+z]=data;spans.append(dict(section=name,address=addr,bytes=z,linked_sha256=hashlib.sha256(data).hexdigest()))
assert spans
linked=O/'lift_calibration-linked.o';linked.write_bytes(patched)
r=json.loads((O/'lift_calibration.receipt.json').read_text());assert r['object']['sha256']==sha(obj)
report=dict(task='T3024',status='PASS_SELECTED_OBJECT_BOUND_TO_FINAL_ELF',object_sha256=sha(obj),linked_object_sha256=sha(linked),spans=spans,artifacts=json.loads((O/'verification.json').read_text())['artifacts'],compile_receipt_sha256=sha(O/'lift_calibration.receipt.json'),limits='Relocated object is ISA input; independent review and ISA pending. Inherited closure has partial provenance.')
(O/'selected-object.json').write_text(json.dumps(report,indent=2)+'\n');print('PASS selected calibration sections:',len(spans))
