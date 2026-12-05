"""Reuses saved T3436 runtime outputs and T3299 writer bank; no compilation."""
import copy,importlib.util,json
from pathlib import Path
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t3449';O.mkdir(exist_ok=True)
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
c=mod('control',W/'scripts/t3299/control.py');j=mod('joint',W/'scripts/t3299/read.py');results=[]
expected={'success':'success','reject':'rejected','unconsumed-timeout':'request_not_consumed','consumed-timeout':'failed','no-admission-timeout':'no_admission','partial-timeout':'failed','false-complete':'failed','bad-mode':'rejected','stale':'failed','snapshot-missing':'failed'}
for case,status in expected.items():
 p=sorted((R/'out/t3436').glob(case+'-*/scene-lines.log'))[-1];text=p.read_text();r=c.parse(text,1000000000,7)
 assert r['status']==status,(case,r)
 assert r['eligible']==(case=='success')
 assert 'RUN_END' in text
 results.append(dict(case=case,source=str(p),report=r))
 if case=='success':success=text
for case,text in [('missing','RUN_END'),('isolated',success.splitlines()[-2]),('truncated',success[:success.index('CAPTURE_CONTROL event=arm_result')]),('foreign-generation',success.replace('generation=7','generation=8')),('foreign-capture',success.replace('capture=1000000000','capture=1000000001')),('lossy-history',success.replace('admitted=3','admitted=2'))]:
 r=c.parse(text,1000000000,7);assert not r['eligible'],case;results.append(dict(case=case,report=r))
spec=json.loads((R/'out/t3299/normal/spec.json').read_text())
# Saved Linux bank paths refer to the same canonical files on Windows.
def windows(v):
 if isinstance(v,str):return v.replace('/mnt/v/','V:/')
 if isinstance(v,dict):return {k:windows(x) for k,x in v.items()}
 return v
spec=windows(spec);base=Path(spec['session_log']).read_text();control=success.replace('capture=1000000000','capture='+str(spec['capture'])).replace('generation=7','generation='+str(spec['generation']))
p=O/'session.log';p.write_text(base+control);spec['session_log']=str(p)
r=j.read(spec);assert r['core_complete'] and r['acquisition_control']['eligible'] and not r['complete'],r
results.append(dict(case='writer-bank-success-insufficient',report=r))
for key,value in [('run','f'*32),('generation',spec['generation']+1),('marker',dict(tramo=99,timestamp_ns=99))]:
 bad=dict(spec);bad[key]=value;r=j.read(bad);assert not r['complete'] and not r['acquisition_control']['eligible'];results.append(dict(case='identity-'+key,report=r))
for case in ('missing-C3','alias'):
 bad=windows(json.loads((R/('out/t3299/'+case+'/spec.json')).read_text()));bad['session_log']=str(p)
 r=j.read(bad);assert not r['core_complete'] and not r['complete'],case;results.append(dict(case='writer-bank-'+case,report=r))
physical=windows(json.loads((R/'out/t3433/T3350-joint-spec.json').read_text()));r=j.read(physical);assert not r['complete'] and not r['core_complete'] and r['acquisition_control']['status']=='record_absent';results.append(dict(case='physical-T3350-rejected',report=r))
(O/'tests.json').write_text(json.dumps(dict(status='PASS',cases=results,limits=['Saved runtime bank uses a controlled provider; T3445 real provider and integral validation pending.','Successful control receipt is necessary, not evidence of valid acquisition. Existing tickets, C0-C3, identity, losses, clock and image gates remain.']),indent=2)+'\n')
print('PASS',len(results),'cases; runtime errors explained; physical T3350 rejected; real provider pending')
