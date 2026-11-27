"""Exact per-operation comparison of preserved GPU readbacks. Never an acceptance gate."""
from pathlib import Path
import hashlib,json,re,sys
root=Path(sys.argv[1]);others=[Path(x) for x in sys.argv[2:]]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=root/'trace';base={p.name:sha(p) for p in a.iterdir()};result={'reference':str(root),'files':len(base),'comparisons':[]}
for other in others:
 b=other/'trace';files={p.name:sha(p) for p in b.iterdir()};diff=[]
 for name in base.keys()|files.keys():
  if base.get(name)!=files.get(name):
   entry={'file':name,'sha256_reference':base.get(name),'sha256_other':files.get(name)}
   if name in base and name in files:
    left=(a/name).read_bytes();right=(b/name).read_bytes();changes=[(i,x,y) for i,(x,y) in enumerate(zip(left,right)) if x!=y]
    entry.update(bytes=len(left),different_bytes=len(changes),first_changes=changes[:32])
   diff.append(entry)
 diff.sort(key=lambda x:(int(re.search(r'op-(\d+)',x['file'])[1]) if 'op-' in x['file'] else 0,x['file']))
 result['comparisons'].append({'other':str(other),'files':len(files),'different_files':len(diff),'differences':diff})
 print(str(other),len(diff),diff[0]['file'] if diff else 'identical',flush=True)
(root.parent/'gpu-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
