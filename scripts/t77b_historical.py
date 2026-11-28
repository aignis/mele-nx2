from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[1];o=r/'out/t77b';results=[]
old=json.loads(Path('/home/icasula/e2-t872-check-config/out/t872/results.json').read_text())['historical']
for x in old:
 p=Path(x['elf']);assert hashlib.sha256(p.read_bytes()).hexdigest()==x['elf_sha256']
 cmd=['python3',str(r/'scripts'/x['checker'])]+(['--elf',str(p)] if x['checker']=='t149_check_run_logs.py' else [str(p)])
 with (o/(x['candidate']+'-'+x['checker']+'.log')).open('w') as f:q=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 assert q.returncode==x['rc'],(x,q.returncode)
 results.append(dict(x,actual_rc=q.returncode))
(o/'historical.json').write_text(json.dumps(dict(status='PASS',historical=results),indent=2))
