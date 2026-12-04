"""Read-only guest alias evidence from exact audio source and selected corpus."""
import json,re,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3413';O.mkdir(exist_ok=True)
src=R/'out/t2423-audio-order/code_124.s';text=src.read_text();f=list(re.finditer(r'(?m)^_fn_(0x[0-9a-f]+):',text));rows=[]
for i,m in enumerate(f):
 if not 0x5eb100<=int(m[1],16)<=0x5ebc80:continue
 body=text[m.start():f[i+1].start() if i+1<len(f) else len(text)]
 rows.append(dict(function=m[1],instructions=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',body)))
(O/'audio-functions.json').write_text(json.dumps(rows,indent=2)+'\n')
(O/'audio-functions.txt').write_text('\n'.join(x['function']+'\n'+'\n'.join(pc+' '+op for pc,op in x['instructions']) for x in rows))
refs=[]
for p in sorted((R/'out/t2354-f41/sources').glob('code_*.s')):
 t=p.read_text();lines=t.splitlines();fn=None;pc=None
 for i,line in enumerate(lines):
  m=re.match(r'_fn_(0x[0-9a-f]+):',line)
  if m:fn=m[1]
  m=re.search(r'// (0x[0-9a-f]+): (.*)',line)
  if m:pc=m[1]
  if re.search(r'\bbl _fn_0x5eb(?:4f0|7b0|8a0|890|940|a90)\b',line):
   refs.append(dict(chunk=p.stem,function=fn,pc=pc,call=line.strip(),context='\n'.join(lines[max(0,i-24):i+5])))
(O/'callers.json').write_text(json.dumps(refs,indent=2)+'\n');print('functions',len(rows),'direct callers',len(refs))
