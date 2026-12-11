"""Reject foreign NRO/session/mark without modifying original producer records."""
import importlib.util,json,copy,hashlib
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3457')
s=importlib.util.spec_from_file_location('joint',W/'scripts/t3299/read.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
spec=json.loads((O/'complete-spec.json').read_text());results=[]
for case in ['foreign-NRO','wrong-digest','foreign-build','foreign-run','foreign-marker','foreign-generation']:
 q=copy.deepcopy(spec)
 if case=='foreign-NRO':
  q['nro']='/mnt/v/masseffect/me1-sw2/out/t3350/T3350-JOINT-ME1.nro';q['nro_sha256']=hashlib.sha256(Path(q['nro']).read_bytes()).hexdigest()
 elif case=='wrong-digest':q['nro_sha256']='f'*64
 elif case=='foreign-build':q['build']='f'*32
 elif case=='foreign-run':q['run']='f'*32
 elif case=='foreign-marker':q['marker']['timestamp_ns']+=1
 else:q['generation']+=1
 r=m.read(q);assert not r['acquisition_control']['eligible'] and not r['complete'],case
 results.append(dict(case=case,control=r['acquisition_control'],issues=r['issues']))
 print('PASS reject',case,flush=True)
(O/'identity-negative.json').write_text(json.dumps(dict(status='PASS',cases=results),indent=2))
