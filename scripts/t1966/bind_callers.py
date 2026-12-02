import os
from pathlib import Path
import hashlib,json,struct
R=Path('V:/masseffect/me1-sw2');O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');g=R/'out/lift/guest_image.bin';b=g.read_bytes();assert hashlib.sha256(b).hexdigest()==json.loads((R/'out/t1931-thor133/startup-proof.json').read_text())['guest_image']['sha256']
assert b[0x164a280:0x164a28b]==bytes.fromhex('554889e589f7e8f5ab6a00')
a=json.loads((O/'live-owners.json').read_text());rows=[]
for x in a['by_caller'][:12]:
 pc=int(x['caller'],16);s=b[pc-5:pc]
 if s[0]==0xe8:kind='direct_rel32';target=hex(pc+struct.unpack_from('<i',s,1)[0]);start=pc-5
 elif b[pc-3:pc-1]==bytes.fromhex('ff50'):kind='indirect_call_RAX_disp8_'+str(struct.unpack('b',b[pc-1:pc])[0]);target=None;start=pc-3
 else:kind='UNDECODED';target=None;start=pc-8
 rows.append(dict(**x,kind=kind,call_start=hex(start),call_bytes=b[start:pc].hex(),target=target,post_call=b[pc:pc+16].hex()))
assert all(x['kind']!='UNDECODED' for x in rows[:4])
result=dict(task='T1966',guest_image_sha256=hashlib.sha256(b).hexdigest(),top_callers=rows,limits=['Direct return sites proved against exact flat guest image','No source-level semantic owner inferred','0x164a28b checked malloc wrapper attributed one level up using proven saved return at RSP+16'])
(O/'caller-binding.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(rows[:4],indent=2))
