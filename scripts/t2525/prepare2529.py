"""Prepare T2529 delivery; favorable T2526 verdict remains mandatory."""
from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parents[2]
p=json.loads((W/'metadata/tasks/T2525/package.json').read_text())
n=Path(p['candidate']['local'])
assert n.stat().st_size==122691640
assert hashlib.sha256(n.read_bytes()).hexdigest()==p['candidate']['sha256']
p['task']='T2529'
p['isa']['commit']='ad842d1a26a1cbacc7b02c6f7bdef6eeb80d69b6'
p['review']={'task':'T2526','status':'PENDING','required':'Favorable verdict for exact final hashes'}
p['upload_argv'][p['upload_argv'].index('--receipt')+1]='metadata/tasks/T2529/ftp.json'
m=W/'metadata/tasks/T2529';m.mkdir(parents=True,exist_ok=True)
(m/'package.json').write_text(json.dumps(p,indent=2)+'\n')
print('Prepared; FTP closed; T2526 pending')
