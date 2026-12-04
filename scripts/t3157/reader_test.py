from pathlib import Path
import json,copy,importlib.util
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3157')
spec=importlib.util.spec_from_file_location('r',W/'scripts/t3157/read.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
tests=json.loads((O/'test.json').read_text());run=Path(next(row['run'] for row in tests['results'] if row['mode']=='complete'));raw=json.loads(next(run.rglob('*.breakdown.json')).read_text());assert r.analyze(raw)['status']=='COMPLETE'
cases=[]
for flag in ['invalid','overflow','cut','loss']:
 d=copy.deepcopy(raw);d[flag]=True;d['complete']=False;assert r.analyze(d)['status']=='INCOMPLETE';cases.append(flag)
for mode in ['cpu_sum','wall_sum','identity_duplicate','opcode_duplicate','bad_driver']:
 d=copy.deepcopy(raw)
 if mode=='cpu_sum':d['scope'][0]['ticks']+=1
 if mode=='wall_sum':d['scope'][0]['wall_ns']+=1
 if mode=='identity_duplicate':d['identities'].append(next(x for x in d['identities'] if not x['draw']))
 if mode=='opcode_duplicate':d['opcodes'].append(d['opcodes'][0])
 if mode=='bad_driver':d['driver_results'][0]['result']=-4
 try:r.analyze(d)
 except ValueError:cases.append(mode)
 else:raise AssertionError(mode)
assert sum(x['packets'] for x in raw['opcodes'])==6
assert sum(x['draw_calls'] for x in raw['opcodes'])==6
assert sum(x['emitted_calls'] for x in raw['opcodes'])==3
assert sum(x['omitted_calls'] for x in raw['opcodes'])==3
assert sum(x['command_capacity'] for x in raw['opcodes'])==24
assert sum(x['calls'] for x in raw['foreign_threads'])==3
assert all(x['cpu_ticks'] is None for x in raw['foreign_threads'])
assert sum(x['suspensions'] for x in raw['opcodes'])==3
(O/'reader-test.json').write_text(json.dumps(dict(status='PASS',cases=cases,source=str(run),clock_hz=raw['frequency_hz'],parent_child_packets=6,draw_calls=6,emitted=3,omitted=3,indirect_capacity_bound=24,suspensions=3),indent=2));print('PASS reader',cases)
