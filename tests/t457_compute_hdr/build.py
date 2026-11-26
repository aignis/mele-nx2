from pathlib import Path
import subprocess,json
b=Path(__file__).resolve().parent
for i,c in enumerate(json.loads((b/'commands.json').read_text())):
 with (b/f'build{i}.log').open('w') as f:r=subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f)
 print(i,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
