"""Preserve historical receipts and verify every original numeric leaf survives."""
import collections,hashlib,importlib.util,json,subprocess
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3271';O.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('correct',W/'scripts/t3271/correct.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def numbers(x):
 if isinstance(x,dict):return sum((numbers(v) for v in x.values()),[])
 if isinstance(x,list):return sum((numbers(v) for v in x),[])
 return [x] if type(x) in (float,int) else []
checks=[]
for task in ['t3251','t3255']:
 p=R/'out'/task/'result.json';raw=p.read_bytes();h=hashlib.sha256(raw).hexdigest();(O/(task+'-original.json')).write_bytes(raw);original=json.loads(raw);corrected=m.correct(original,dict(path=str(p),sha256=h));(O/(task+'-corrected.json')).write_text(json.dumps(corrected,indent=2)+'\n')
 # The old proxy threshold is retained, independently of the unassessed guest threshold.
 oldnums=collections.Counter(numbers(original));newnums=collections.Counter(numbers(corrected));assert not (oldnums-newnums)
 assert corrected['absolute_threshold']['passes'] is None and not corrected['absolute_threshold']['evaluable'];assert not corrected['le85ms_accredited']
 for name,s in original['sessions'].items():assert m.rename(s)==corrected['sessions'][name]
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h
 checks.append(dict(task=task,original_sha256=h,all_numeric_values_preserved=True,session_values_and_eligibility_unchanged=True,original_untouched=True))
p=subprocess.run(['python3',str(W/'scripts/t3251/read.py'),'--t3143','out/t3252/originals-for-E2.json'],capture_output=True,text=True);(O/'reread.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
r=json.loads((O/'reread.json').read_text());previous=json.loads((O/'t3255-corrected.json').read_text());assert r['sessions']==previous['sessions'];assert r['absolute_threshold']==previous['absolute_threshold']
(O/'verification.json').write_text(json.dumps(dict(status='PASS',checks=checks,reread_matches_historical_corrected_sessions=True,correction='85 ms per guest frame unevaluable; 205.66086956521738 ms per completed publication remains unchanged'),indent=2)+'\n');print('PASS all original numeric values, sessions, eligibility and hashes preserved; corrected reader agrees')
