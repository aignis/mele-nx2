"""Run unchanged expanded semaphore bank under AArch64 QEMU, both production bodies."""
from pathlib import Path
import subprocess,json,hashlib
r=Path('/mnt/v/masseffect/me1-sw2/out/t2747/bank');b=Path('/tmp/me1-build/t2747-qemu');b.mkdir(parents=True,exist_ok=True);results=[]
for mode in ['baseline','candidate']:
 exe=b/mode;cmd=['aarch64-linux-gnu-gcc','-static','-std=c11','-O1','-g','-pthread',*(['-DPER_OBJECT'] if mode=='candidate' else []),str(r/'bank.c'),'-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
 command=['qemu-aarch64-static','-cpu','max',str(exe)];p=subprocess.run(command,capture_output=True,text=True,timeout=120);(r/(mode+'.qemu.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(mode,p.stdout,p.stderr)
 x=json.loads(p.stdout);assert x['status']=='PASS';results.append(dict(mode=mode,result=x,compile=cmd,command=command,binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest()));print('QEMU_PASS',mode,flush=True)
assert results[0]['result']['semantic_digest']==results[1]['result']['semantic_digest']
(r/'qemu.json').write_text(json.dumps(dict(status='PASS',rows=results,scope='Directed expanded T2477 bank on actual semaphore bodies; pthread provider, WG disabled'),indent=2))
