from pathlib import Path
import re,json,hashlib
B=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus');O=Path('/mnt/v/masseffect/me1-sw2/out/127-cpu-jumptables')
rows=[];hashes=[]
for s in sorted(B.glob('code_*.s')):
 effective=O.parent/'126-cpu-jumptable/code_111.s' if s.name=='code_111.s' else s
 text=effective.read_text();hashes.append(dict(source=str(effective),sha256=hashlib.sha256(effective.read_bytes()).hexdigest()))
 for m in re.finditer(r'^_fn_0x([0-9a-f]+):\n(.*?)(?=^\.globl _fn_|\Z)',text,re.M|re.S):
  a=int(m[1],16);labels=[int(t,16) for t in re.findall(r'^L_fn_0x'+m[1]+r'_loc_0x([0-9a-f]+):',m[2],re.M)];labels.append(a)
  rows.append(dict(Entry=a,Source=str(effective),Labels=labels))
(O/'scan-input.json').write_text(json.dumps(rows));(O/'source-hashes.json').write_text(json.dumps(hashes,indent=2));print('inputs',len(rows),'sources',len(hashes))
