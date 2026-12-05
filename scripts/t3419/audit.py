"""Verify selected Join objects and extract finite lifecycle evidence; no runtime changes."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3419';O.mkdir(exist_ok=True)
sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];old=json.loads((R/'out/t3405/evidence.json').read_text());objects=[]
for name in ['lift_threads.o','sw_libc_shims.o','code_123.o','code_124.o']:
 p=Path(next(p for p in sel if p.endswith('/'+name)));h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==sel[str(p)];objects.append(dict(path=str(p),sha256=h))
 for row in old['objects']:
  if row['path']==str(p):
   for s in row['sources']:
    q=Path(s['snapshot']);assert hashlib.sha256(q.read_bytes()).hexdigest()==s['sha256']
# Saved broad search is candidate enumeration, not points-to analysis.
rows=json.loads((O/'callers.json').read_text());direct=[r for r in rows if r['absolute']];assert not direct
text=(R/'out/t3405/lift_threads--lift_threads.c').read_text();a=text.index('static int native_join_result_impl');b=text.index('static void thread_event',a)
(O/'join.txt').write_text(text[a:b])
for token in ['idx==g_current_idx','t->detached || t->native_joining','rc && rc!=ETIMEDOUT','UINT64_MAX,value']:assert token in text[a:b]
# Entire containing functions retain branch context and emitted addresses.
s=(R/'out/t2354-f41/sources/code_124.s').read_text();fs=[]
for fn in ['5eb7b0','5eb8a0','5eba90']:
 a=s.index('\n_fn_0x'+fn+':');b=s.find('\n_fn_0x',a+1);body=s[a:b];fs.append(dict(function=fn,instructions=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',body)))
(O/'lifecycle.json').write_text(json.dumps(dict(objects=objects,functions=fs,direct_B20_references=direct,generic_candidates=len(rows),limits=['No general indirect-call points-to proof','No physical failure observed','F4 source is address reference; patched object checked separately']),indent=2)+'\n')
print('PASS selected objects',len(objects),'source snapshots checked; direct B+20 RIP references',len(direct),'generic unresolved candidates',len(rows))
