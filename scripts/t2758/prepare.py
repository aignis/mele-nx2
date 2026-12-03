"""Prepare only the two explicitly approved T2756 NROs, without connecting."""
import json,hashlib,subprocess
from pathlib import Path
P=Path('V:/masseffect/me1-sw2');O=P/'out/t2758';files=[]
for candidate in ('t2715','t2731'):
 raw=subprocess.check_output(['git','show','cb7b97f1:metadata/tasks/T2756/'+candidate+'.json'],cwd=P)
 j=json.loads(raw);assert j['status']=='ELIGIBLE_DIAGNOSTIC_DELIVERY'
 local=Path(j['nro'].replace('/mnt/v/','V:/'));assert local.stat().st_size==j['bytes'] and hashlib.sha256(local.read_bytes()).hexdigest()==j['sha256']
 files.append(dict(local=str(local),remote='/switch/'+local.name,sha256=j['sha256'],bytes=j['bytes']))
 (O/(candidate+'-approval.json')).write_bytes(raw)
(O/'upload.json').write_text(json.dumps(dict(files=files,record_inventory=True),indent=2)+'\n')
print([(x['remote'],x['sha256'][:8],x['bytes']) for x in files])
