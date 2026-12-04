from pathlib import Path
import json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3143';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=lambda p:json.loads(Path(p).read_text());h=j(R/'out/t3140-build/handoff.json')
loads=lambda p:{l[5:].strip() for l in p.read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
old=loads(R/'out/t2643/switch.map');expected=set(old)
for s in h['substitutions']:
 expected.remove(s.get('old',s.get('archive')));expected.add(s['new'] if 'old'in s else str(O/'libvideocore-t3143.a'))
actual=loads(O/'switch.map');assert actual==expected,(actual-expected,expected-actual)
selected=j(O/'identity.json')['selected'];assert actual==set(selected),(actual-set(selected),set(selected)-actual)
for p,v in selected.items():assert sha(p)==v,p
baseline=j(R/'out/t2643/identity.json')['selected']['switch'];accepted={x['path']:x['sha256'] for x in j(R/'out/t2440-f4-final-isa/input-delta.json')['inputs']}
for p in old&actual:assert sha(p)==baseline.get(p,accepted.get(p)),p
# GNU ar member census, including long names.
def members(p):
 b=Path(p).read_bytes();assert b[:8]==b'!<arch>\n';i=8;names=b'';out={}
 while i<len(b):
  hd=b[i:i+60];assert hd[58:]==b'`\n';n=hd[:16].decode().strip();z=int(hd[48:58]);v=b[i+60:i+60+z];i+=60+z+(z%2)
  if n=='//':names=v;continue
  if n=='/':continue
  if n.startswith('/') and n[1:].isdigit():n=names[int(n[1:]):].split(b'/\n',1)[0].decode()
  else:n=n.rstrip('/')
  assert n not in out,n
  out[n]=hashlib.sha256(v).hexdigest()
 return out
s=h['substitutions'][0];a=members(s['archive']);b=members(O/'libvideocore-t3143.a');assert a.keys()==b.keys();changed=[n for n in a if a[n]!=b[n]];assert changed==['backend.cpp.o'],changed;assert b[changed[0]]==s['new_sha256']
for row in h['objects']:assert sha(row['path'])==row['sha256']
art={n:sha(O/n) for n in ['switch.elf','switch-nx2.elf','switch.map','T3143-overlap.nro']}
for n,v in art.items():assert v==j(O/'receipt.json')['artifacts'][n]['sha256']
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
r=dict(task='T3145',status='PASS_INCREMENTAL_ISA_AND_EFFECTIVE_INPUT_DELTA',artifacts=art,load_count=len(actual),retained_loads=len(old&actual),archive_members=len(a),changed_archive_members=changed,isa=j(O/'isa/objects-result.json'),limitations='Inherited control ISA accepted by exact input hashes. No physical performance claim; inherited source-object coverage remains partial.')
(O/'isa/receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps({k:v for k,v in r.items() if k!='isa'},indent=2))
