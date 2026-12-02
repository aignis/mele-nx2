"""Bind eight effective instrumented sources to historical code before stripping.
Full object equality is stronger; loaded sections + symbolic relocations + guest
symbol offsets establish code equality where assembler metadata differs.
"""
from pathlib import Path
import json,subprocess,hashlib,struct
from elf import Elf
from build import sha
O=Path('/mnt/v/masseffect/me1-sw2/out/t1967')
def signature(path):
 e=Elf(path);rel=[]
 for sec in e.sections:
  if sec[1]!=4:continue
  for off in range(sec[4],sec[4]+sec[5],sec[9]):
   addr,info,addend=struct.unpack_from('<QQq',e.data,off);s=e.tables[sec[6]][info>>32]
   rel.append((e.secname(sec[7]),addr,info&0xffffffff,s['name'] or (e.secname(s['idx']) if isinstance(s['idx'],int) and s['idx']<len(e.sections) else str(s['idx'])),addend))
 return dict(allocated=sorted((e.secname(i),s[1],s[2],s[5],hashlib.sha256(e.payload(s) if s[1]!=8 else b'').hexdigest()) for i,s in enumerate(e.sections) if s[2]&2 and s[5]),relocations=sorted(rel),guest_symbols=sorted((s['name'],e.secname(s['idx']),s['value'],s['size']) for s in e.symbols() if s['name'].startswith('_fn_0x') and s['idx']))
rows=[]
for row in json.loads((O/'receipt.json').read_text())['rows']:
 if row['action']!='strip_and_assemble':continue
 dest=Path('/tmp/me1-build/t1967')/('baseline-'+row['name']);cmd=[row['command'][0],'-c','-mcpu=cortex-a78c+crypto',row['source'],'-o',str(dest)];subprocess.run(cmd,check=True)
 a=signature(row['input_object']);b=signature(dest);checks={k:a[k]==b[k] for k in a};assert all(checks.values()),(row['name'],checks)
 rows.append(dict(name=row['name'],source=row['source'],source_sha256=sha(row['source']),command=cmd,expected=row['input_object_sha256'],actual=sha(dest),object_identical=sha(dest)==row['input_object_sha256'],checks=checks,normalized_signature_sha256=hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()))
(O/'eight-source-object-binding.json').write_text(json.dumps(dict(status='PASS_CODE_AND_RELOCATIONS',rows=rows),indent=2)+'\n');print('PASS',len(rows),'effective source/object bindings')
