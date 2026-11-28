"""Reproduce T899 offline divergence evidence; never changes the equivalence gate."""
import argparse, collections, difflib, hashlib, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from submit_signature import decode

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def packets(case, event):
    out=[]
    for b in event['buffers']:
        p=case/b['path']; assert sha(p)==b['sha256'] and p.stat().st_size==b['size']
        out.extend(decode(p.read_bytes()))
    return out

def analyze(root):
    cases=[root/str(n) for n in (1,2)]
    manifests=[json.loads((c/'capture.json').read_text()) for c in cases]
    submits=[[e for e in m['events'] if e['kind']=='submit'] for m in manifests]
    decoded=[[packets(c,e) for e in es] for c,es in zip(cases,submits)]
    different=[i+1 for i,(a,b) in enumerate(zip(*submits)) if a['buffers']!=b['buffers']]
    selected=[different[0],next(i for i in different if 30<i<=150)]
    evidence=[]
    for sid in selected:
        ps=[d[sid-1] for d in decoded]
        keys=lambda p:[(x.get('opcode'),x['header'],tuple(x.get('payload',[]))) for x in p]
        edits=[]
        for tag,i,j,k,l in difflib.SequenceMatcher(None,keys(ps[0]),keys(ps[1]),autojunk=False).get_opcodes():
            if tag!='equal': edits.append(dict(kind=tag,left=ps[0][i:j],right=ps[1][k:l]))
        evidence.append(dict(submit=sid,bytes=[s[sid-1]['buffers'][0]['size'] for s in submits],
            opcode_counts=[dict(collections.Counter(x.get('name','type2') for x in p)) for p in ps],
            work=[[x['work'] for x in p if 'work' in x] for p in ps],packet_edits=edits))
    runs=[]
    for c,ds in zip(cases,decoded):
        bounds=json.loads((c/'boundaries.json').read_text());flips=json.loads((c/'flips.json').read_text())
        log=(c/'qemu.log').read_text()
        runs.append(dict(log_sha256=sha(c/'qemu.log'),command_sha256=sha(c/'command.json'),
            first_flip_ns=flips[0]['ns'],startup_to_first_flip_s=(flips[0]['ns']/1e9-bounds['30']['starttime']/100),
            checkpoints=bounds,
            interval_blocks=int(bounds['150']['progress']['blocks'])-int(bounds['30']['progress']['blocks']),
            interval_dispatches=sum(x.get('opcode')==0x15 for p in ds[30:150] for x in p),
            interval_draws=sum('work' in x and x['work']['kind'].startswith('draw') for p in ds[30:150] for x in p),
            movies=[l for l in log.splitlines() if '.bik' in l.lower()],
            clock_results=[l for l in log.splitlines() if 'HOST_HLE_CALL sceKernelGetProcessTimeCounter ' in l]))
    return dict(schema='t899-offline-diagnosis-v1',different_submits=different,selected=evidence,runs=runs,
        established=[
            'Extra compute work is real: selected submissions contain 9 versus 18 dispatches, not merely NOP/address differences.',
            'Draw arguments match; shader/user-data register payloads differ. Resource bytes were not captured: resource identity/content cannot be certified.',
            'Both open GLO_Relay_LOAD.bik; identical pc_736500 checkpoints identify a revisit, not equal movie frame/state or equal CPU work.',
            'AArch64 HLE reads cntvct_el0, including process time/TSC and clock APIs. T84 seed controls injected delays, not guest time or thread schedule.',
            'Native threads and an atomic global perturbation sequence leave ordering host-dependent; equal seed is not deterministic replay.'],
        causal_limit='Clock returns/frame indices are absent from existing logs. Temporal/scheduling nondeterminism is established in the harness; assigning the extra compute pass specifically to Bink timing versus scheduling is not proven offline.',
        proposed_minimum=[
            'Keep the strict gate unchanged; do not normalize NOPs, pointers, registers or extra work into acceptance.',
            'Before another full capture, use harness-only wrappers to record/replay all guest clock-family results and output structs from entry, keyed by accredited logical thread/API/ordinal; reject call-order mismatch.',
            'Use a short bounded control to log movie/frame progress and clock reads around the first divergent submit. Matching a clock origin alone or advancing time per HLE call is insufficient.',
            'If replayed clocks still diverge, constrain/replay scheduling at existing harness boundaries before full A/A; no E1 collector changes.'],
        gate_changed=False,resource_bytes_captured=False,new_guest_runs=0)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    result=analyze(a.run);a.out.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(selected=[e['submit'] for e in result['selected']],different=len(result['different_submits']),runs=[{k:v for k,v in r.items() if k in ('interval_blocks','interval_dispatches','interval_draws','startup_to_first_flip_s')} for r in result['runs']]),indent=2))
