from pathlib import Path
import json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';P=O/'I03-immutable-fastpath';v=json.loads((P/'verification.json').read_text());h=v['artifacts']['nro']['sha256'];vh=hashlib.sha256((P/'verification.json').read_bytes()).hexdigest()
for name in ['review-final.txt','startup-review.txt']:
 t=(P/name).read_text();assert 'ESTADO: hecho (T1814)' in t and h in t
assert vh in (P/'review-final.txt').read_text()
i=json.loads((P/'isa.json').read_text());assert i['status']=='PASS_ISA_ONLY' and i['hashes']['artifacts']['nro']==h and i['hashes']['verification']==vh
n=R/v['artifacts']['nro']['path'];assert n.stat().st_size==190664760 and hashlib.sha256(n.read_bytes()).hexdigest()==h
(O/'gates-I03.json').write_text(json.dumps(dict(verification_sha256=vh,nro_sha256=h,dictamens={x:hashlib.sha256((P/x).read_bytes()).hexdigest() for x in ['review-final.txt','startup-review.txt','isa.json']}),indent=2))
subprocess.run(['python3',str(R/'tools/sw2_ftp'),'put',str(n),'/switch/I03-immutable-fastpath-ME1.nro','--receipt',str(O/'upload-receipt-I03.json')],check=True)
