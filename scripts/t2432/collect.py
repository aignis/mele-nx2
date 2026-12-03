#!/usr/bin/env python3
"""Offline-configurable T2424 perf breakpoint collector and identity reducer."""
import argparse, json, time

PCS = {'11c969':'96b648','205029':'d8a688','16446de':'7039d00','16446e8':'7039d84','16446fc':'7039e6c','60b73b':'207b0e4','2d524':'5b801c','2d532':'5b8088','64d323':'21a2c78'}
BASE=0x1216f6f0
STRIDE=263744
FIELDS={'fn':0,'arg':8,'generation':48,'state':56,'pthread':112}

def reduce_hit(hit, before, after, tid_lifetimes):
    slot=hit.get('slot')
    if slot not in before or slot not in after: return dict(hit=hit,association='discard',reason='slot_missing')
    a,b=before[slot],after[slot]
    if a.get('generation') != b.get('generation'): return dict(hit=hit,association='discard',reason='generation_changed')
    matches=[life for life in tid_lifetimes if life['tid']==hit['tid'] and life['start']<=hit['time'] and (life.get('end') is None or hit['time']<life['end'])]
    if len(matches)!=1: return dict(hit=hit,association='discard',reason='tid_lifetime_ambiguous' if matches else 'tid_lifetime_unproven')
    return dict(hit=hit,association='slot',slot=slot,generation=a['generation'],tid_lifetime=matches[0])

def validate(records):
    assert len(records)==9
    for r in records:
        assert 0 <= r['duration'] <= 5 and r['hits'] <= 1000
        assert r['point'] in PCS
        assert r['inherit']==0 and r['event_per_tid']
    return True

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',action='store_true');p.add_argument('--output',default='t2432.jsonl');a=p.parse_args()
    if a.plan:
        print(json.dumps({'elf':'out/t2328-af-variant/lift-host-thor-af-t2328','sha256':'e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3','points':PCS,'windows':9,'max_seconds':5,'max_hits':1000,'inherit':0,'event_per_tid':True,'registers':['x0','x24','x28','x26','x19','x20','x21','x23','x30'],'slot_base':hex(BASE),'slot_stride':STRIDE,'fields':FIELDS,'memory_reads_per_hit':0,'receiver_claim_from_x24':False},indent=2));return
    raise SystemExit('Live perf collection is deliberately disabled in this offline build; use --plan')
if __name__=='__main__': main()
