from pathlib import Path
import json,subprocess
p=Path(__file__).resolve().parents[2];o=p/'out/t1104';b=json.loads((o/'build.json').read_text())
for name,args in [('compile',b['compile']),('link',b['link'])]:
 with (o/(name+'.log')).open('w') as f:subprocess.run(args,cwd=b['cwd'],stdout=f,stderr=f,check=True)
