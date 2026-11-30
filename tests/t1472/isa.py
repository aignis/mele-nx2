from pathlib import Path
import subprocess,json,hashlib
R=Path(__file__).resolve().parents[2];O=R/'out/t1472/native';checks=[]
for obj in sorted(O.glob('*.o')):
 report=O/(obj.stem+'-isa.json')
 subprocess.run(['python3','/mnt/v/masseffect/me1-sw2/out/124-isa-fixed/audit.py',str(obj),str(report)],check=True)
 d=json.loads(report.read_text());assert not d['prohibited'] and not d['observed_sme_sve'];checks.append(dict(object=obj.name,sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),instructions=d['decoded_words'],prohibited=0,sme_sve=0))
(O/'isa.json').write_text(json.dumps(checks,indent=2)+'\n')
