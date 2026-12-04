"""Draft normalized adapter for 4aa93eea CP exclusive ledger; wire format pending.
python scripts/t3172/read.py INPUT.json OUTPUT.json
Ticks remain raw until sums reconcile; wall_ns is nanoseconds. Capacity is an
upper bound for indirect commands, never observed GPU drawings.
"""
import json,sys
from pathlib import Path
SCOPES=('gap','rest','packet_exclusive','draw_exclusive','OnSubmit','Flush','instrumentation')
U64=(1<<64)-1

def require(ok,why):
    if not ok:raise ValueError(why)
def number(n):return type(n) is int and 0<=n<=U64

def analyze(d):
    require(d['schema']=='T3157-normalized-draft','unsupported draft schema')
    reasons=[]
    for flag in ('invalid','overflow','cut','in_transition'):
        if d[flag] is not False:reasons.append(flag)
    if d['unassigned_intervals']:reasons.append('unassigned intervals')
    a,b=d['first'],d['last']
    require(all(number(p[k]) for p in (a,b) for k in ('ticks','wall_ns','frequency','handle','result')),'invalid endpoint counter')
    if a['result'] or b['result'] or not a['frequency'] or not a['handle'] or a['handle']!=b['handle'] or a['frequency']!=b['frequency'] or b['ticks']<a['ticks'] or b['wall_ns']<a['wall_ns']:reasons.append('invalid CPU read/handle/frequency/monotonicity')
    require(number(d['generation']) and d['generation']>0,'missing generation')
    def bins(bs):
        require(set(bs)==set(SCOPES),'missing/unknown exclusive scope')
        require(all(number(bs[s][k]) for s in SCOPES for k in ('ticks','wall_ns','intervals')),'invalid scope value')
    bins(d['scope']);ops={};tickets={}
    for op in d['opcodes']:
        key=(op['ticket'],op['route'],op['opcode'])
        require(key not in ops and number(op['ticket']) and op['ticket']>0 and type(op['route']) is int and 0<=op['route']<4 and type(op['opcode']) is int and 0<=op['opcode']<258,'duplicate/invalid opcode key')
        bins(op['exclusive']);require(all(number(op[k]) for k in ('packets','draw_calls','emitted_calls','omitted_calls','command_capacity')),'invalid count')
        require(type(op['dynamic_count']) is bool,'invalid dynamic count flag')
        ops[key]=op;tickets.setdefault(op['ticket'],[]).append(op)
    if len(tickets)>3:reasons.append('ticket capacity')
    if len(d['identities'])>262144:reasons.append('identity capacity')
    packets={};draws={}
    for row in d['identities']:
        key=(row['ticket'],row['route'],row['opcode']);require(key in ops,'unselected ticket/opcode')
        require(all(number(row[k]) for k in ('packet_id','draw_id','command_capacity')) and row['packet_id']>0,'invalid identity')
        if row['draw_id']==0:
            require(row['packet_id'] not in packets,'duplicate packet identity');packets[row['packet_id']]=key
        else:
            require(row['draw_id'] not in draws,'duplicate draw identity');draws[row['draw_id']]=row
            if row['resolved'] is not True:reasons.append('draw result missing')
            require(type(row['emitted']) is bool and type(row['dynamic_count']) is bool,'invalid draw result')
    for row in draws.values():
        require(packets.get(row['packet_id'])==(row['ticket'],row['route'],row['opcode']),'draw packet association mismatch')
    for key,op in ops.items():
        rr=[r for r in draws.values() if (r['ticket'],r['route'],r['opcode'])==key]
        observed=dict(packets=sum(v==key for v in packets.values()),draw_calls=len(rr),emitted_calls=sum(r['resolved'] is True and r['emitted'] for r in rr),omitted_calls=sum(r['resolved'] is True and not r['emitted'] for r in rr),command_capacity=sum(r['command_capacity'] for r in rr),dynamic_count=any(r['dynamic_count'] for r in rr))
        for k,v in observed.items():
            if op[k]!=v:reasons.append('opcode '+str(key)+' '+k+' count mismatch')
    total={k:sum(d['scope'][s][k] for s in SCOPES) for k in ('ticks','wall_ns')}
    if any(v>U64 for v in total.values()):reasons.append('counter sum overflow')
    if total['ticks']!=b['ticks']-a['ticks'] or total['wall_ns']!=b['wall_ns']-a['wall_ns']:reasons.append('global exact reconciliation failed')
    unassigned={}
    for scope in SCOPES:
        unassigned[scope]={k:d['scope'][scope][k]-sum(op['exclusive'][scope][k] for op in ops.values()) for k in ('ticks','wall_ns','intervals')}
        if any(v<0 for v in unassigned[scope].values()):reasons.append('ticket scope exceeds global '+scope)
        if scope not in ('gap','instrumentation') and any(unassigned[scope].values()):reasons.append('unattributed '+scope)
    ticket_totals=[dict(ticket=t,**{k:sum(op['exclusive'][s][k] for op in rr for s in SCOPES) for k in ('ticks','wall_ns','intervals')}) for t,rr in sorted(tickets.items())]
    return dict(eligible=not reasons,reasons=sorted(set(reasons)),schema_status='DRAFT_NORMALIZED_EXPORTER_PENDING',generation=d['generation'],exclusive_global=d['scope'],exclusive_ticket_totals=ticket_totals,opcodes=d['opcodes'],unattributed_by_scope=unassigned,total=dict(**total,cpu_ns=total['ticks']*1000000000//a['frequency'] if a['frequency'] and not reasons else None),limits=['Exclusive scope totals only; nested costs must already be charged once by producer.','Gap/instrumentation may be unticketed and are reported separately. Other unattributed intervals invalidate attribution.','command_capacity is not observed GPU draw count. CPU is ThreadTickCount ticks; wall_ns is nanoseconds.','Draft normalized fixture is not a real exporter or complete session.'])

if __name__=='__main__':
    result=analyze(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')));Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n');print('eligible',result['eligible'])
