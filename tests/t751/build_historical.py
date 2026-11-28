from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t751/historical-build';o.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e3-t603-fixed-build');jobs=json.loads((base/'commands.json').read_text())
_,cmd,cwd=next(j for j in json.loads(Path('/home/icasula/e3-t603-retranslate-barriers/commands.json').read_text()) if j[0]=='shared_memory_barrier_pass');cmd=list(cmd);cmd[cmd.index('-c')+1]=str(r/'tests/t748/candidate_barrier.cpp');cmd[cmd.index('-o')+1]=str(o/'barrier.o')
with (o/'compile.log').open('w') as f:subprocess.run(cmd,cwd=cwd,stdout=f,stderr=f,check=True)
_,link,cwd=jobs[-1];link=[str(o/'barrier.o') if x.endswith('/shared_memory_barrier_pass.o') else x for x in link];link[link.index('-o')+1]=str(o/'replay')
with (o/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,stdout=f,stderr=f,check=True)
(o/'commands.json').write_text(json.dumps([cmd,link],indent=2));print('historical build PASS')
