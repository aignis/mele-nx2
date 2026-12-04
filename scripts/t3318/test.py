import json,copy,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('native',Path(__file__).with_name('read.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
O=Path('/mnt/v/masseffect/me1-sw2/out/t3318');d=max((O/'producer').glob('complete-*'),key=lambda p:p.stat().st_mtime);base=m.load(d);results=[]
def check(name,data,want):
 r=m.contract.analyze(data);(O/(name+'-trace.json')).write_text(json.dumps(data,indent=2));(O/(name+'-result.json')).write_text(json.dumps(r,indent=2));assert r['eligible']==want,(name,r['issues']);assert not r['cpu_prorated'];results.append(dict(case=name,eligible=r['eligible'],issues=r['issues']))
 return r
r=check('native',base,True)
raw=json.loads(next(d.glob('*.segments.json')).read_text());assert any(x['first_frame']!=x['last_frame']for x in raw['segments'])
for raw,q in zip(base['intervals'],r['intervals']):assert q['cpu_ticks']==raw['end']['cpu_ticks']-raw['begin']['cpu_ticks']
for name,edit in [('incompatible-clock',lambda p:p['end']['clock'].update(origin='incompatible')),('query-failed',lambda p:p['end'].update(cpu_rc=1)),('cross-phase',lambda p:p['end']['identity'].update(epoch=999)),('outside-phase',lambda p:p['end'].update(after_tick=base['phase_bounds'][1]+1))]:
 data=copy.deepcopy(base);p=next(x for x in data['intervals']if x['role']=='cp');edit(p);check(name,data,False)
(O/'reader-tests.json').write_text(json.dumps(dict(status='PASS',source=str(d),cases=results),indent=2));print('PASS native writers, intact CPU across cuts and four rejected incompatible endpoints')
