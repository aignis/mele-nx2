#!/usr/bin/env python3
"""Capture dependency/source/object association of the actual isolated Ninja builds."""
from pathlib import Path
import subprocess,json,hashlib,sys,shlex
T,O=map(Path,sys.argv[1:]);recipe=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
lock=json.loads((recipe/'inputs.lock.json').read_text())
for p,h in lock['files'].items():assert sha(p)==h,p
rows=[];files={};missing=[]
for B in [T/'build',T/'host-build']:
 data=subprocess.check_output(['ninja','-C',str(B),'-t','deps'],text=True)
 (O/(B.name+'-deps.txt')).write_text(data)
 deps={};current=None
 for line in data.splitlines():
  if line and not line.startswith(' '):current=line.split(': #deps ')[0];deps[current]=[]
  elif line.startswith('    ') and current:deps[current].append(line.strip())
 for x in json.loads((B/'compile_commands.json').read_text()):
  args=shlex.split(x['command']);out=x.get('output') or args[args.index('-o')+1];obj=B/out
  if not obj.exists():continue
  src=(B/x['file']).resolve();names=deps.get(out,[])
  for n in [str(src),*names]:
   p=(B/n).resolve()
   if p.is_file():files[str(p)]=sha(p)
   else:missing.append(str(p))
  rows.append(dict(build=str(B),source=str(src),source_sha256=sha(src),object=str(obj),object_sha256=sha(obj),command=x['command'],dependencies=names))
(O/'compile-receipts.json').write_text(json.dumps(dict(records=rows,dependencies=files,missing=sorted(set(missing)),lock_sha256=sha(recipe/'inputs.lock.json'),recipe_sha256=sha(recipe/'rebuild.py')),indent=2)+'\n')
assert not missing,sorted(set(missing))[:10]
print('RECEIPTS',len(rows),'dependencies',len(files),'locked',len(lock['files']))
