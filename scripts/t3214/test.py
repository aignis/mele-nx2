import json,importlib.util,hashlib
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3214';O.mkdir(exist_ok=True)
s=importlib.util.spec_from_file_location('session',W/'scripts/t3181/run.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
source=json.loads((R/'out/t3209/preflight.json').read_text());trace=Path(source['source_trace']);assert hashlib.sha256(trace.read_bytes()).hexdigest()==source['source_trace_sha256']
nro=R/'out/t2643/F4-V1-T2592-ME1.nro';sha=hashlib.sha256(nro.read_bytes()).hexdigest();e=O/'original-evidence.json';e.write_text(json.dumps(dict(nro_sha256=sha,joint_trace=str(trace))))
r=m.run(nro,sha,O/'original-rejection',e);j=r['results']['joint_trace'];assert not r['eligible'] and not j['eligible'];codes=[i['code']for i in j['issues']];assert codes.count('DUPLICATE_ADMISSIONS')==3 and codes.count('FRAME_ENDPOINTS')==1
assert next(i for i in j['issues']if i['code']=='FRAME_ENDPOINTS')['missing']==[3]
assert [p['admitted']for p in j['presentations']]==[[102,102],[103,103],[104,104]] and [p['waited']for p in j['presentations']]==[[102],[103],[104]]
(O/'rejection.json').write_text(json.dumps(dict(status='PASS_REJECT_ORIGINAL',source_trace=str(trace),source_sha256=source['source_trace_sha256'],codes=codes,three_intervals_verified=False,T3213='PENDING'),indent=2));print('PASS separate duplicate admissions and missing C3; original admitted/waited lists retained')
