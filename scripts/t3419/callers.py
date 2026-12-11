import re,json,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3419';O.mkdir(exist_ok=True)
rows=[]
for p in (R/'out/t2354-f41/sources').glob('code_*.s'):
 t=p.read_text(); ins=list(re.finditer(r'// 0x([0-9a-f]+): ([^\n]*)',t))
 for i,m in enumerate(ins):
  pc=int(m[1],16);op=m[2];n=int(ins[i+1][1],16) if i+1<len(ins) else pc
  rip=re.search(r'RIP([+-])0x([0-9a-f]+)',op)
  absolute=n+(1 if rip and rip[1]=='+' else -1)*int(rip[2],16) if rip else None
  if absolute==0x2675ac8 or ('CALL' in op and re.search(r'\[R\w+\+0x20\]',op)):
   fn=re.findall(r'\n_fn_(0x[0-9a-f]+):',t[:m.start()])[-1]
   rows.append(dict(file=p.name,function=fn,pc=hex(pc),op=op,absolute=hex(absolute) if absolute else None))
(O/'callers.json').write_text(json.dumps(rows,indent=2));print('candidates',len(rows))
for x in rows:
 if x['absolute']: print(x)

