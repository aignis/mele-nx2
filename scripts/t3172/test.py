"""Synthetic draft coverage; real exporter output is still required."""
import copy,json
from pathlib import Path
import read as m
O=Path('/mnt/v/masseffect/me1-sw2/out/t3172');O.mkdir(exist_ok=True)
def bins():return {s:dict(ticks=0,wall_ns=0,intervals=0) for s in m.SCOPES}
def op(t,opcode,scopes):
    b=bins()
    for s in scopes:b[s]=dict(ticks=10,wall_ns=20,intervals=1)
    return dict(ticket=t,route=0,opcode=opcode,exclusive=b,packets=0,draw_calls=0,emitted_calls=0,omitted_calls=0,command_capacity=0,dynamic_count=False)
a=op(101,45,['rest','packet_exclusive','draw_exclusive']);a.update(packets=1,draw_calls=2,emitted_calls=1,omitted_calls=1,command_capacity=8,dynamic_count=True)
b=op(102,257,['OnSubmit','Flush'])
def ident(draw,cap,emitted,dynamic):return dict(ticket=101,route=0,opcode=45,packet_id=1,draw_id=draw,command_capacity=cap,resolved=draw!=0,emitted=emitted,dynamic_count=dynamic)
d=dict(schema='T3157-normalized-draft',generation=77,invalid=False,overflow=False,cut=False,in_transition=False,unassigned_intervals=0,first=dict(ticks=100,wall_ns=1000,frequency=1000000000,handle=99,result=0),last=dict(ticks=170,wall_ns=1140,frequency=1000000000,handle=99,result=0),scope={s:dict(ticks=10,wall_ns=20,intervals=1) for s in m.SCOPES},opcodes=[a,b],identities=[ident(0,0,False,False),ident(1,7,True,True),ident(2,1,False,False)])
r=m.analyze(d);assert r['eligible'],r['reasons']
assert r['total']['ticks']==70 and [t['ticks'] for t in r['exclusive_ticket_totals']]==[30,20]
assert sum(b['ticks'] for b in r['unattributed_by_scope'].values())==20
cases=[]
def reject(label,fn):
    bad=copy.deepcopy(d);fn(bad)
    try:q=m.analyze(bad)
    except (ValueError,KeyError,TypeError) as e:cases.append(dict(case=label,reason=str(e)));return
    assert not q['eligible'],label;cases.append(dict(case=label,reasons=q['reasons']))
reject('double-exclusive-cost',lambda x:x['opcodes'][0]['exclusive']['packet_exclusive'].update(ticks=20))
reject('global-mismatch',lambda x:x['last'].update(ticks=171))
reject('draw-count',lambda x:x['opcodes'][0].update(draw_calls=3))
reject('packet-count',lambda x:x['opcodes'][0].update(packets=2))
reject('missing-draw-result',lambda x:x['identities'][1].update(resolved=False))
reject('duplicate-draw',lambda x:x['identities'].append(copy.deepcopy(x['identities'][1])))
reject('capacity-count',lambda x:x['opcodes'][0].update(command_capacity=9))
reject('unattributed-cost',lambda x:x['opcodes'][0]['exclusive']['rest'].update(ticks=0,wall_ns=0,intervals=0))
reject('frequency',lambda x:x['last'].update(frequency=1))
for flag in ('invalid','overflow','cut','in_transition'):reject(flag,lambda x,f=flag:x.update({f:True}))
reject('unassigned-interval',lambda x:x.update(unassigned_intervals=1))
for name,obj in [('synthetic-input',d),('synthetic-result',r),('tests',dict(pass_all=True,synthetic=True,exporter_pending=True,cases=cases))]:(O/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
print('PASS exclusive ticket/global/opcode/draw reconciliation, unattributed cost and 14 rejections; exporter pending')
