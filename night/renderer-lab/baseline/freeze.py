from pathlib import Path
import json,shutil,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/renderer-lab/baseline';O.mkdir(exist_ok=True);F=O/'frozen';F.mkdir(exist_ok=True)
M=Path('/home/icasula/e2-t1404-merged');G=R/'out/124-terminal-fixed/candidate-inputs/gpu';rows=json.loads((M/'merged-receipt.json').read_text())['objects'];later={r['member']:r for r in json.loads((G/'receipt.json').read_text())['objects']};files={};units=[]
for row in rows:
 row=later.get(row['member'],row);cmd=row['command'];dep=G/(row['member']+'.d') if row['member'] in later else M/(row['member']+'.d')
 if row['member']=='exit_hooks.cpp.o':
  pkg=R/'out/t1404-abort-chain';cmd=json.loads((pkg/'native/1-command.json').read_text());dep=pkg/'native/exit_hooks.cpp.o.d';row=dict(row,sha256='24520af6c97ea0090835fe7ae38609f9ab219ce7038114d3bb4276125a9f090c')
 paths=[Path(p) for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()];deps=[]
 for p in paths:
  if not p.is_file():raise RuntimeError('missing '+str(p))
  key=str(p);deps.append(key)
  if key not in files:
   data=p.read_bytes();sha=hashlib.sha256(data).hexdigest();project=key.startswith('/home/icasula/') and '/sysroot/' not in key or key.startswith('/mnt/v/masseffect/me1-sw2/')
   entry=dict(path=key,sha256=sha,project=project)
   if project:
    rel=hashlib.sha256(key.encode()).hexdigest()[:16]+'/'+p.name;dest=F/rel;dest.parent.mkdir(exist_ok=True);dest.write_bytes(data);entry['git_path']='scripts/t1749/frozen/'+rel;entry['snapshot']=str(dest)
   files[key]=entry
 units.append(dict(member=row['member'],command=cmd,source=cmd[cmd.index('-c')+1],dependencies=deps,expected_sha256=row['sha256']))
(O/'inputs.json').write_text(json.dumps(dict(units=units,files=files),indent=2));print('FROZEN',len(units),'TU',len(files),'dependencies',sum(x['project'] for x in files.values()),'Git blobs')
