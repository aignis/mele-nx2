import re,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');t=(R/'out/t2354-f41/sources/code_123.s').read_text();f=list(re.finditer(r'(?m)^_fn_(0x[0-9a-f]+):',t));rows=[]
for i,m in enumerate(f):
 if not 0x5ea900<=int(m[1],16)<=0x5eb4e0:continue
 b=t[m.start():f[i+1].start() if i+1<len(f) else len(t)];rows.append(dict(function=m[1],instructions=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',b)))
(R/'out/t3413/outer-functions.json').write_text(json.dumps(rows,indent=2));(R/'out/t3413/outer-functions.txt').write_text('\n'.join(x['function']+'\n'+'\n'.join(pc+' '+op for pc,op in x['instructions']) for x in rows))
