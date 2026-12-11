"""Independently compare every saved dispatch edge with reconstructed metadata."""
from pathlib import Path
import re,json,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2273-jump-metadata';I=R/'out/t2213-f3-corpus/inputs';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.loads((R/'out/t2213-f3-corpus/input-manifest.json').read_text());expected=[];actual=[];fixture=None
for inp in manifest['inputs']:
 p=I/inp['name'];assert sha(p)==inp['sha256']
 if not p.name.startswith('code_'):continue
 text=p.read_text();fn=pc=None;current=None;blocks=[]
 for line in text.splitlines():
  m=re.fullmatch('_fn_0x([0-9a-f]+):',line)
  if m:fn=int(m[1],16)
  m=re.match('    // 0x([0-9a-f]+): ',line)
  if m:pc=int(m[1],16)
  m=re.fullmatch('    b.lo L_fn_0x([0-9a-f]+)_outside_0x([0-9a-f]+)',line)
  if m:
   assert (fn,pc)==(int(m[1],16),int(m[2],16));current=dict(chunk=p.stem,function=fn,site=pc,targets=[]);expected.append(current)
  m=re.fullmatch('    cbz x16, L_fn_0x([0-9a-f]+)_loc_0x([0-9a-f]+)',line)
  if m and current is not None:
   assert int(m[1],16)==fn;current['targets'].append(int(m[2],16))
  if re.fullmatch('L_fn_0x[0-9a-f]+_not_local_0x[0-9a-f]+:',line):current=None
 rows=json.loads((O/'metadata'/p.stem/'jump-tables.json').read_text()) or []
 actual += [dict(chunk=p.stem,**row) for row in rows]
 if p.stem=='code_008':
  body=text.split('_fn_0x7b330:\n',1)[1].split('\n.globl ',1)[0];n=len(re.findall(r'^L_fn_0x7b330_loc_0x[0-9a-f]+:',body,re.M));assert n==817,n
  fixture=next(row for row in rows if row['site']==0x7e595);assert fixture==dict(function=0x7b330,site=0x7e595,targets=[0x7e597,0x7e5b9,0x7e5ca,0x7e5ea,0x7e602,0x7e61a])
assert actual==expected,(len(actual),len(expected))
assert len(actual)==8300,len(actual)
(O/'inventory.json').write_text(json.dumps(dict(status='PASS_METADATA_EQUALITY',sites=len(actual),fixture_blocks=817,fixture=fixture,input_manifest_sha256=sha(R/'out/t2213-f3-corpus/input-manifest.json'),rows=actual),indent=2)+'\n')
print('PASS 8300 ordered function/site/targets; fixture817 blocks and six targets')
