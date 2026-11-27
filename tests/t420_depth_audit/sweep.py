from pathlib import Path
import subprocess,json
b=Path(__file__).parent
results=[]
base=(b/'baseline/present-0.rgba').read_bytes();mask=(b/'baseline/draw-0027-stencil.bin').read_bytes()
for n in range(28,35):
 subprocess.run(['python3',str(b/'run.py'),'skip%d'%n,str(n)],check=True)
 raw=(b/('skip%d'%n)/'present-0.rgba').read_bytes()
 results.append(dict(draw=n,changed_pixels=sum(raw[i:i+4]!=base[i:i+4] for i in range(0,len(raw),4)),mask_rgb_sum=sum(sum(raw[4*i:4*i+3]) for i,m in enumerate(mask) if m)))
 print(results[-1],flush=True)
(b/'sweep.json').write_text(json.dumps(results,indent=2))
