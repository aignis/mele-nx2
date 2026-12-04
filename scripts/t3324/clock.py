import subprocess,json,hashlib,time
from pathlib import Path
W=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t3324-clock');B.mkdir(parents=True,exist_ok=True);O=Path('/mnt/v/masseffect/me1-sw2/out/t3324');O.mkdir(exist_ok=True)
results=[]
for arch,cc,run in [('native','gcc',[]),('arm64','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu'])]:
 binary=B/arch;cmd=[cc,'-O2',str(W/'clock.c'),'-o',str(binary)];subprocess.run(cmd,check=True)
 p=subprocess.run(run+[str(binary)],capture_output=True,text=True,check=True,timeout=90);(O/(arch+'-clock.jsonl')).write_text(p.stdout);results.append(dict(arch=arch,command=cmd,run=run+[str(binary)],rows=[json.loads(l)for l in p.stdout.splitlines()]))
(O/'clock-isolation.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256((W/'clock.c').read_bytes()).hexdigest(),results=results),indent=2));print(json.dumps(results,indent=2))
