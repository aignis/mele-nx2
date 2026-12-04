"""Find materialized audio entry addresses and record caller CFG instructions."""
import json,re,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3413';sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];refs=[];chunks={}
for p in sorted((R/'out/t2354-f41/sources').glob('code_*.s')):
 t=p.read_text()
 for m in re.finditer(r'movz (x\d+), #0x(b4f0|b7b0|b890|b8a0|b940|ba90), lsl #0\n\s*movk \1, #0x5e, lsl #16',t):
  fs=t.rfind('\n_fn_0x',0,m.start());fe=t.find('\n_fn_0x',m.end());body=t[fs:fe if fe>=0 else len(t)];fn=re.search(r'_fn_(0x[0-9a-f]+):',body)[1]
  pre=t[:m.start()];pc=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',pre[-1500:])[-1]
  refs.append(dict(chunk=p.stem,function=fn,pc=pc,target='0x5e'+m[2],instructions=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',body)))
  chunks[p.stem]=dict(source=str(p),source_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
for chunk,row in chunks.items():
 p=Path(next(p for p in sel if p.endswith('/'+chunk+'.o')));h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==sel[str(p)];row.update(object=str(p),object_sha256=h)
 d=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',str(p)],text=True);(O/(chunk+'.dis')).write_text(d)
(O/'entry-references.json').write_text(json.dumps(dict(references=refs,chunks=chunks),indent=2)+'\n')
for x in refs:print(x['chunk'],x['function'],x['pc'],x['target'])
