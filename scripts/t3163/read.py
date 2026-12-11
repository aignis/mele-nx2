"""T3160 local join validation, normalized input contract v1.
python scripts/t3163/read.py INPUT.json OUTPUT.json
Producer wire adapter is pending. This validates recorded cuts, not #834 windows
or whole-session eligibility; no associations may be inferred by the adapter.
"""
import json,sys
from pathlib import Path

def require(ok,reason):
    if not ok:raise ValueError(reason)

def integer(value,minimum=0):
    return type(value) is int and value>=minimum

def analyze(data, require_session_identity=True):
    require(data['schema']=='T3160-normalized-v1','unsupported normalized schema')
    require(data['loss'] is False,'capture losses')
    identity=data['identity']
    require(integer(identity.get('generation'),1),'missing capture generation')
    if require_session_identity:
        require(all(identity.get(k) for k in ('build','run','mark_ns')),'missing capture identity')
    if identity.get('mark_ns') is not None:require(integer(identity['mark_ns'],1),'invalid mark')
    cuts={}
    for c in data['cuts']:
        require(c['id'] not in cuts,'duplicate cut')
        require(c['generation']==identity['generation'],'mixed cut generations')
        require(c['valid'] is True and c['main_rc']==0,'invalid main endpoint')
        require(all(integer(c[k],1) for k in ('handle','frequency_hz')),'invalid handle/frequency')
        require(all(integer(c[k]) for k in ('wall_ns','main_ticks','rv_frame')),'invalid cut counter')
        cuts[c['id']]=c
    require(len(cuts)>=2,'missing cuts')
    ordered=sorted(cuts.values(),key=lambda c:c['rv_frame'])
    require([c['rv_frame'] for c in ordered]==list(range(ordered[0]['rv_frame'],ordered[0]['rv_frame']+len(ordered))),'missing RV_FRAME cut')
    deltas={}
    for a,b in zip(ordered,ordered[1:]):
        require(a['handle']==b['handle'],'main handle changed')
        require(a['frequency_hz']==b['frequency_hz'],'main frequency changed')
        require(b['main_ticks']>=a['main_ticks'] and b['wall_ns']>a['wall_ns'],'counter/time regression')
        ticks=b['main_ticks']-a['main_ticks'];wall=b['wall_ns']-a['wall_ns']
        cpu=ticks*1000000000//a['frequency_hz']
        require(cpu<=wall,'main CPU exceeds elapsed wall')
        deltas[(a['id'],b['id'])]=dict(start_cut=a['id'],end_cut=b['id'],main_handle=a['handle'],frequency_hz=a['frequency_hz'],main_cpu_ticks=ticks,main_cpu_ns=cpu,wall_ns=wall)
    results=[];seen=set();used=set();issues=[]
    for p in data['presentations']:
        key=(p['start_cut'],p['end_cut'])
        require(key in deltas,'missing/nonconsecutive presentation endpoints')
        require(key not in used,'ambiguous duplicate presentation/cut association');used.add(key)
        require(p['generation']==identity['generation'],'mixed presentation generations')
        require(integer(p['present_id'],1) and p['present_id'] not in seen,'duplicate/invalid presentation');seen.add(p['present_id'])
        require(p['admitted_overflow']==0 and p['waited_overflow']==0,'ticket list overflow')
        for name in ('admitted_tickets','waited_tickets'):
            require(isinstance(p[name],list) and all(integer(t,1) for t in p[name]),'unknown/invalid ticket in '+name)
            require(len(p[name])==len(set(p[name])),'duplicate ticket in '+name)
        complete=p['association_complete'] is True
        if not complete:issues.append(dict(present_id=p['present_id'],reason='incomplete/ambiguous recorded association'))
        results.append(dict(present_id=p['present_id'],generation=p['generation'],**deltas[key],admitted_tickets=p['admitted_tickets'],waited_tickets=p['waited_tickets'],association_complete=complete,waited_not_admitted=sorted(set(p['waited_tickets'])-set(p['admitted_tickets'])),admitted_not_waited=sorted(set(p['admitted_tickets'])-set(p['waited_tickets']))))
    require(used==set(deltas),'unmapped cut interval')
    results.sort(key=lambda r:r['present_id'])
    require([p['present_id'] for p in results]==list(range(results[0]['present_id'],results[0]['present_id']+len(results))),'presentation ID gap')
    return dict(eligible=not issues,scope='T3160 normalized recorded local joins only; not full joint-session or #834 eligibility',identity=identity,presentations=results,issues=issues,limits=['Admitted and waited lists stay distinct; a waited ticket may predate this admission interval.','No CPU divided among tickets; the main delta belongs to its two RV_FRAME cuts.','Producer adapter must bind these recorded identities and cuts; synthetic normalized data is not producer validation.'])

if __name__=='__main__':
    try:r=analyze(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
    except (ValueError,KeyError,TypeError) as e:r=dict(eligible=False,reasons=[str(e)])
    Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('eligible',r['eligible']);sys.exit(0 if r['eligible'] else 2)

