from pathlib import Path
import subprocess,json,shutil
O=Path(__file__).resolve().parent; auditor=O/'isa-audit.py';shutil.copy2(O.parent/'125-indirect-savedata-isa/audit.py',auditor);result={}
for obj in sorted((O/'objects').glob('*.o')):
 path=O/(obj.name+'.isa.json');subprocess.run(['python3',str(auditor),str(obj),str(path)],check=True);r=json.loads(path.read_text());assert not r['prohibited'] and not r['observed_sme_sve'];result[obj.name]=r
(O/'isa-objects.json').write_text(json.dumps(dict(status='PASS',objects=result,scope='Eight changed runtime/profiler objects only; final NRO requires own ISA gate'),indent=2));print('ISA OBJECTS PASS',len(result))
