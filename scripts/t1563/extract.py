from pathlib import Path
import json,re,hashlib,collections
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/9060-site-classification');P=O.parent/'127-cpu-jumptables';wanted={int(x['function'][6:],16) for x in json.loads((P/'t1511/remaining-sites.json').read_text())}|{0x1625d00,0x1627200,0x1648010};refs=json.loads((O.parent/'127-jumptable-corpus-prepared/receipt.json').read_text())['corpus'];inputs=[];functions=0;selected=0
f=(O/'corpus-context.jsonl').open('w');fn=None;ins=[];source=None;labels=[]
def finish():
 global functions,selected
 if fn is None:return
 if ins:f.write(json.dumps(dict(entry=fn,source=str(source),selected=fn in wanted,instructions=ins,labels=labels),separators=(',',':'))+'\n');functions+=1;selected+=fn in wanted
for ref in refs:
 source=Path(ref).with_suffix('.s')
 if source.name=='code_008.s':source=P/'t1511/code_008.s'
 if source.name=='code_111.s':source=O.parent/'126-cpu-jumptable/code_111.s'
 data=source.read_bytes();inputs.append(dict(path=str(source),sha256=hashlib.sha256(data).hexdigest()));fn=None;ins=[];labels=[]
 for l in data.decode().splitlines():
  m=re.match(r'_fn_0x([0-9a-f]+):',l)
  if m:finish();fn=int(m[1],16);ins=[];labels=[];continue
  m=re.match(r'L_fn_0x[0-9a-f]+_loc_0x([0-9a-f]+):',l)
  if m and fn in wanted:labels.append(int(m[1],16))
  m=re.match(r'    // 0x([0-9a-f]+): (.*)',l)
  if m and fn is not None and (fn in wanted or m[2].startswith(('CALL ','JMP .','JMP 0x'))):ins.append([int(m[1],16),m[2]])
 finish()
f.close();(O/'source-binding.json').write_text(json.dumps(inputs,indent=2));print('extracted functions',functions,'selected',selected,flush=True)
