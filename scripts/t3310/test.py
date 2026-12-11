import json,copy,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('read.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);O=Path('/mnt/v/masseffect/me1-sw2/out/t3310');O.mkdir(exist_ok=True)
i=dict(build='1'*32,run='a'*32,marker=dict(tramo=1,timestamp_ns=1),phase='joint',epoch=2,generation=10)
c=dict(source='system_tick',frequency_hz=1000000000,origin='Horizon monotonic boot tick',origin_verified=True,origin_evidence='SYNTHETIC SDK common tick fixture; not console accreditation',offset_ticks=0)
def interval(name,role,l,h,cpu):
 thread=dict(handle=7 if role=='main'else 8,tid=7 if role=='main'else 8,generation=1)
 def end(t,ticks):return dict(clock=c,identity=i,before_tick=t,after_tick=t+2,cpu_ticks=ticks,cpu_frequency_hz=c['frequency_hz'],cpu_rc=0,thread=thread)
 return dict(id=name,role=role,identity=i,begin=end(l,100),end=end(h,100+cpu))
base=dict(schema='T3305-system-tick-v1',identity=i,clock=c,phase_bounds=[0,1000],closed=True,loss=0,intervals=[interval('main','main',10,100,20),interval('cp','cp',150,250,10)])
results=[]
def check(name,d,eligible):
 r=m.analyze(d);assert r['eligible']==eligible,(name,r);assert r['exact_simultaneous_execution_ns']is None and not r['cpu_prorated'];(O/(name+'-input.json')).write_text(json.dumps(d,indent=2));(O/(name+'-result.json')).write_text(json.dumps(r,indent=2));results.append(dict(case=name,eligible=r['eligible'],issues=r['issues']));return r
r=check('serial',base,True);assert r['concurrency']['ticks_bounds']==[0,0]
d=copy.deepcopy(base);d['intervals'][1]=interval('cp','cp',50,150,0);r=check('concurrent-sleeping-thread',d,True);assert r['concurrency']['ticks_bounds']==[48,52] and r['intervals'][1]['cpu_ns']==0 and r['intervals'][0]['cpu_ns']==20
for name,fn in [
 ('clock-offset',lambda d:d['intervals'][1]['begin'].update(clock=dict(c,offset_ticks=100))),
 ('origin-mismatch',lambda d:d['intervals'][1]['end'].update(clock=dict(c,origin='other clock'))),
 ('segment-crossed',lambda d:d['intervals'][1]['end'].update(after_tick=1001)),
 ('lost-endpoint',lambda d:d['intervals'][1].pop('end')),
 ('crossed-phase',lambda d:d['intervals'][1]['end'].update(identity=dict(i,epoch=1))),
 ('no-origin-evidence',lambda d:d['clock'].update(origin_evidence='')),
 ('query-failure',lambda d:d['intervals'][1]['end'].update(cpu_rc=1)),
 ('frequency-mismatch',lambda d:d['intervals'][1]['end'].update(cpu_frequency_hz=1)),
 ('query-reversed',lambda d:d['intervals'][1]['begin'].update(before_tick=999)),
]:
 d=copy.deepcopy(base);fn(d);r=check(name,d,False);assert r['concurrency']is None
(O/'tests.json').write_text(json.dumps(dict(status='PASS',scope='Synthetic contract inputs; no runtime producer changes or physical clock accreditation.',cases=results),indent=2));print('PASS serial, concurrent sleeping thread and nine incomplete/incoherent clock cases')
