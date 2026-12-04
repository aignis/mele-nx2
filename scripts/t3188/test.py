"""Synthetic #860 recipe; final T3161/E3 wire adapter pending."""
import copy,json
from pathlib import Path
import read as m
O=Path('/mnt/v/masseffect/me1-sw2/out/t3188');O.mkdir(exist_ok=True)
threads=[(7,1,['main'],5000000),(8,1,['CP'],8000000),(9,1,['audio'],2000000)]
cuts=[dict(id='C'+str(i),ordinal=i,wall_ns=i*20000000,threads=[dict(handle=h,generation=g,roles=roles,ticks=i*cpu,frequency_hz=1000000000,valid=True) for h,g,roles,cpu in threads]) for i in range(4)]
frames=[]
for i in range(3):
 spans=[]
 for name,lo,hi,ca,cb in [('semaphore',1000000,9000000,500000,1500000),('gpu',10000000,14000000,2000000,2500000)]:spans.append(dict(type=name,begin_wall_ns=i*20000000+lo,end_wall_ns=i*20000000+hi,begin_main_ticks=i*5000000+ca,end_main_ticks=i*5000000+cb,main_handle=7,main_generation=1,frequency_hz=1000000000,valid=True,exclusive=True))
 frames.append(dict(frame=i,begin_cut='C'+str(i),end_cut='C'+str(i+1),expected_threads=[[h,g] for h,g,_,_ in threads],roster_complete=True,waits_complete=True,wait_spans=spans))
d=dict(schema='T3188-normalized-draft',cuts=cuts,frames=frames,third_ticket_end_wall_ns=55000000)
r=m.analyze(d);assert r['complete'] and len(r['frames'])==3
for f in r['frames']:
 assert (f['wall_ns'],f['main_cpu_ns'],f['wait_nonexecuting_ns'],f['unattributed_nonexecuting_ns'])==(20000000,5000000,dict(semaphore=7000000,gpu=3500000),4500000)
 assert sum('CP' in t['roles'] for t in f['thread_cpu'])==1
cases=[]
def check(label,fn,throws=False):
 bad=copy.deepcopy(d);fn(bad)
 try:q=m.analyze(bad)
 except (ValueError,KeyError,TypeError) as e:assert throws;cases.append(dict(case=label,reason=str(e)));return
 assert not throws and not q['complete'],label;cases.append(dict(case=label,uncovered=[f for f in q['frames'] if not f['complete']]))
check('missing-final-cut-even-ticket3-finished',lambda x:x['cuts'].pop())
check('audio-endpoint',lambda x:x['cuts'][2]['threads'].pop())
check('main-read',lambda x:x['cuts'][1]['threads'][0].update(valid=False))
check('wait-coverage',lambda x:x['frames'][1].update(waits_complete=False))
check('roster-coverage',lambda x:x['frames'][1].update(roster_complete=False))
check('overlapping-waits',lambda x:x['frames'][0]['wait_spans'][1].update(begin_wall_ns=8000000),True)
check('CP-alias',lambda x:x['cuts'][0]['threads'].append(copy.deepcopy(x['cuts'][0]['threads'][1])),True)
check('two-CP-handles',lambda x:x['cuts'][0]['threads'][2].update(roles=['CP']),True)
check('duplicate-frame-interval',lambda x:x['frames'].append(copy.deepcopy(x['frames'][0])),True)
for name,obj in [('input',d),('result',r),('tests',dict(pass_all=True,synthetic=True,producer_wire_pending=True,cases=cases))]:(O/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')
print('PASS three frame rows; CPU/wait/rest exclusive; CP once; nine missing-coverage/double-count cases')
