#!/usr/bin/env python3
"""Offline-configurable T2424 perf breakpoint collector and identity reducer."""
import argparse, json, time, subprocess
from pathlib import Path

PCS = {'11c969':'96b648','205029':'d8a688','16446de':'7039d00','16446e8':'7039d84','16446fc':'7039e6c','60b73b':'207b0e4','2d524':'5b801c','2d532':'5b8088','64d323':'21a2c78'}
BASE=0x1216f6f0
STRIDE=263744
FIELDS={'fn':0,'arg':8,'generation':48,'state':56,'pthread':112}

def reduce_hit(hit, before, after, tid_lifetimes):
    slot=hit.get('slot')
    if slot not in before or slot not in after: return dict(hit=hit,association='discard',reason='slot_missing')
    a,b=before[slot],after[slot]
    if a.get('generation') != b.get('generation'): return dict(hit=hit,association='discard',reason='generation_changed')
    if not a.get('stable') or not b.get('stable'): return dict(hit=hit,association='discard',reason='snapshot_unstable')
    if any(a.get(k)!=b.get(k) for k in ('fn','arg','state','pthread','tid')): return dict(hit=hit,association='discard',reason='slot_changed')
    if a.get('tid') != hit['tid']: return dict(hit=hit,association='discard',reason='slot_tid_unproven')
    matches=[life for life in tid_lifetimes if life['tid']==hit['tid'] and life.get('stable') and life['start']<=hit['time'] and (life.get('end') is not None and hit['time']<life['end'])]
    if len(matches)!=1: return dict(hit=hit,association='discard',reason='tid_lifetime_ambiguous' if matches else 'tid_lifetime_unproven')
    return dict(hit=hit,association='slot',slot=slot,generation=a['generation'],tid_lifetime=matches[0])

def summarize(records):
    before={r['slot']:r for r in records if r.get('snapshot')=='before'}
    after={r['slot']:r for r in records if r.get('snapshot')=='after'}
    tb={r['tid']:r['start_ticks'] for r in records if r.get('task_snapshot')=='before'}
    ta={r['tid']:r['start_ticks'] for r in records if r.get('task_snapshot')=='after'}
    complete=[r for r in records if r.get('complete')]
    return dict(stable_slots=[slot for slot,a in before.items() if slot in after and a.get('stable') and after[slot].get('stable') and all(a.get(k)==after[slot].get(k) for k in FIELDS)],
        stable_tid_start_ticks={tid:start for tid,start in tb.items() if ta.get(tid)==start},
        lost=sum(r.get('lost',0) for r in complete),
        pending_bytes=sum(r.get('pending_bytes',0) for r in records),
        hit_cap=any(r.get('hit_cap',False) for r in records),
        complete=bool(complete),association='unproven',
        limitation='Double reads are not atomic; no calibrated pthread/TID layout; no negative conclusion from missing hits, losses or pending bytes; task creation during a window is not covered')

def validate(records):
    assert len(records)==9
    for r in records:
        assert 0 <= r['duration'] <= 5 and r['hits'] <= 1000
        assert r['point'] in PCS
        assert r.get('lost',0)>=0
        assert r['inherit']==0 and r['event_per_tid']
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',action='store_true');p.add_argument('--summarize');p.add_argument('--pid',type=int);p.add_argument('--binary');p.add_argument('--output',default='t2432.jsonl');a=p.parse_args()
    if a.summarize:
        print(json.dumps(summarize([json.loads(r) for r in Path(a.summarize).read_text().splitlines()]),indent=2));return
    if a.plan:
        print(json.dumps({'elf':'out/t2328-af-variant/lift-host-thor-af-t2328','sha256':'e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3','points':PCS,'windows':9,'max_seconds':5,'max_hits':1000,'inherit':0,'event_per_tid':True,'registers':['x0','x24','x28','x26','x19','x20','x21','x23','x30'],'slot_base':hex(BASE),'slot_stride':STRIDE,'fields':FIELDS,'memory_reads_per_hit':0,'receiver_claim_from_x24':False},indent=2));return
    if not a.pid or not a.binary: p.error('--pid and --binary required for Linux ARM64 collection')
    with open(a.output,'x') as out:
        for point,pc in PCS.items():
            out.write(json.dumps({'point':point,'pc':pc,'begin':True})+'\n');out.flush()
            result=subprocess.run([a.binary,str(a.pid),'5','0x'+pc,hex(BASE)],stdout=out,timeout=10)
            if result.returncode: raise SystemExit(f'capture failed point={point} rc={result.returncode}')
    # Raw snapshots do not establish pthread/TID identity without a calibrated layout.

if __name__=='__main__': main()
