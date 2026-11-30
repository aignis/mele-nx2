from pathlib import Path
import re,json,collections
import sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
rows=[json.loads(l) for l in (O/'functions.jsonl').open()];by_source=collections.defaultdict(dict)
for r in rows:by_source[r['Source']][r['Entry']]=r
missing=[];jumps=0;counts=[]
for src,functions in by_source.items():
 fn=None;pc=None;targets=set();old={}
 def finish():
  if pc is not None:old[pc]=set(targets)
 for line in Path(src).open():
  m=re.match(r'_fn_0x([0-9a-f]+):',line)
  if m:finish();fn=int(m[1],16);pc=None;old={};functions[fn]['OldJumps']=old
  m=re.match(r'    // 0x([0-9a-f]+): (.*)',line)
  if m:
   finish();pc=None;targets=set()
   if m[2].startswith('JMP ') and not m[2].startswith(('JMP .','JMP 0x')):pc=int(m[1],16);jumps+=1
  if pc is not None:
   m=re.search(r'\b(?:cbz|cbnz|b(?:\.[a-z]+)?) .*?L_fn_0x[0-9a-f]+_loc_0x([0-9a-f]+)',line)
   if m:targets.add(int(m[1],16))
 finish()
 for r in functions.values():
  old=r.pop('OldJumps',{});new={int(pc):ts for pc,ts in (r['Tables'] or {}).items()}
  for pc,ts in new.items():
   absent=sorted(set(ts)-old.get(pc,set()))
   counts.append(dict(function=hex(r['Entry']),jump=hex(pc),existing=len(old.get(pc,set())),recovered=len(ts),absent=len(absent)))
   if absent:missing.append(dict(function=hex(r['Entry']),jump=hex(pc),source=src,targets=list(map(hex,absent)),old=list(map(hex,sorted(old.get(pc,set()))))))
(O/'dispatch-gaps.json').write_text(json.dumps(missing,indent=2));(O/'per-jump-counts.json').write_text(json.dumps(counts,indent=2));print('indirect sites',jumps,'recovered sites',len(counts),'gaps',len(missing),'destinations',sum(len(r['targets']) for r in missing))
for r in missing:print(r)
