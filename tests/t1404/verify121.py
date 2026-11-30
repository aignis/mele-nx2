from pathlib import Path
import json,hashlib
def members(p):
 data=p.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;names={};table=b''
 while pos<len(data):
  head=data[pos:pos+60];assert head[58:]==b'`\n';length=int(head[48:58]);name=head[:16].decode().strip();body=data[pos+60:pos+60+length];pos+=60+length+(length%2)
  if name=='//':table=body;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=table[int(name[1:]):].split(b'/\n')[0].decode()
  else:name=name.rstrip('/')
  assert name not in names;names[name]=hashlib.sha256(body).hexdigest()
 return names






O=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared');C=O/'candidate-inputs';B=O/'base119'
base=members(B/'libshadps4_videocore_sw2.a');candidate=members(C/'libshadps4_videocore_sw2.a');recipe=json.loads((C/'merged-receipt.json').read_text());expected={x['member']:x['sha256'] for x in recipe['objects']}
assert set(candidate)==set(base)|{'exit_hooks.cpp.o'}
for n,h in expected.items():assert candidate[n]==h
for n,h in base.items():
 if n not in expected:assert candidate[n]==h,n
rows=[]
for r in recipe['objects']:
 dep=(C/(r['member']+'.d')).read_text();cmd=r['command'];src=Path(cmd[cmd.index('-c')+1]);assert src.read_bytes()==(C/'source'/src.name).read_bytes();assert str(src) in dep
 rows.append(dict(member=r['member'],object_sha256=r['sha256'],source=src.name,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),dep_sha256=hashlib.sha256((C/(r['member']+'.d')).read_bytes()).hexdigest(),first_include=cmd[1]))
assert len(rows)==15
(O/'archive-members.json').write_text(json.dumps(dict(base119=base,candidate=candidate,rebuilt=sorted(expected),changed=[k for k in base if base[k]!=candidate[k]],added=['exit_hooks.cpp.o'],unchanged=sum(h==candidate[n] for n,h in base.items())),indent=2)+'\n')
(O/'source-object-binding.json').write_text(json.dumps(rows,indent=2)+'\n')
print('PASS archive membership and all 15 rebuilt source/object/dependency bindings')
