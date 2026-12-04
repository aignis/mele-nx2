"""Retained synthetic C0/C1/C2 recipe; replay adapter output with read.py."""
import copy,json,sys
from pathlib import Path
import read as m
O=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/mnt/v/masseffect/me1-sw2/out/t3163')
O.mkdir(parents=True,exist_ok=True)
data=dict(schema='T3160-normalized-v1',loss=False,identity=dict(build='synthetic',run='C0-C1-C2',mark_ns=100,generation=7),cuts=[dict(id='C'+str(i),generation=7,valid=True,main_rc=0,handle=42,frequency_hz=1000000000,wall_ns=100000000+i*20000000,main_ticks=1000+i*5000000,rv_frame=i) for i in range(3)],presentations=[dict(generation=7,present_id=i+1,start_cut='C'+str(i),end_cut='C'+str(i+1),admitted_tickets=[101+2*i,102+2*i],waited_tickets=[102] if i==0 else [103,104],admitted_overflow=0,waited_overflow=0,association_complete=True) for i in range(2)])
r=m.analyze(data);assert r['eligible'] and len(r['presentations'])==2
assert all(p['main_cpu_ns']==5000000 and p['wall_ns']==20000000 for p in r['presentations'])
assert r['presentations'][0]['admitted_tickets']==[101,102] and r['presentations'][0]['waited_tickets']==[102]
assert r['presentations'][1]['admitted_tickets']==[103,104]
cases=[]
def reject(label,fn):
    bad=copy.deepcopy(data);fn(bad)
    try:out=m.analyze(bad)
    except (ValueError,KeyError,TypeError) as e:cases.append(dict(case=label,reason=str(e)));return
    assert not out['eligible'],label
    cases.append(dict(case=label,issues=out['issues']))
reject('missing C1',lambda d:d['cuts'].pop(1))
reject('changed main handle',lambda d:d['cuts'][1].update(handle=99))
reject('changed frequency',lambda d:d['cuts'][1].update(frequency_hz=500000000))
reject('missing main tick endpoint',lambda d:d['cuts'][1].pop('main_ticks'))
reject('invalid endpoint result',lambda d:d['cuts'][1].update(main_rc=1))
reject('admitted overflow',lambda d:d['presentations'][0].update(admitted_overflow=1))
reject('waited overflow',lambda d:d['presentations'][0].update(waited_overflow=1))
reject('ambiguous association',lambda d:d['presentations'][0].update(association_complete=False))
reject('unknown ticket',lambda d:d['presentations'][0].update(admitted_tickets=[0]))
reject('mixed generation',lambda d:d['cuts'][1].update(generation=8))
reject('lost capture',lambda d:d.update(loss=True))
reject('duplicate interval mapping',lambda d:d['presentations'].append(copy.deepcopy(d['presentations'][0])))
(O/'synthetic-input.json').write_text(json.dumps(data,indent=2)+'\n');(O/'synthetic-result.json').write_text(json.dumps(r,indent=2)+'\n');(O/'tests.json').write_text(json.dumps(dict(pass_all=True,synthetic=True,producer_wire_adapter_pending=True,ticket_labels={'A':101,'B':102,'C':103,'D':104},cases=cases),indent=2)+'\n')
print('PASS two main deltas; distinct admission/wait lists; twelve rejection cases')
