"""Run: python scripts/t2654/test.py --out V:/masseffect/me1-sw2/out/t2654

Two immutable T2624 bank captures plus deterministic interval/error controls.
No runtime, capture or performance measurement is launched.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from extract import analyze, read, FIELDS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--captures', type=Path, default=Path('V:/masseffect/me1-sw2/out/t2624-on-04'))
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    results = {}
    for mode in ('native', 'arm'):
        root = a.captures / (mode+'-happy')
        binary = root/'flip-trace-120.bin'; meta = root/'flip-trace-120.json'
        events, tail = read(binary); metadata = json.loads(meta.read_text())
        d = analyze(events, metadata, tail)
        assert not d['issues'], d['issues']
        assert d['counts'] == dict(submit=121, present_job=120, wait=120, acquire=120, present=120)
        assert len(d['tickets']) == 120 and len(d['ticket_snapshots']) == 121
        assert all(t['enqueue_tid'] != t['completion_tid'] for t in d['tickets'])
        # Source bank joins CP before the API wait; it does not contain a main wait.
        assert all(s['reason']=='cp_pending' and not s['on_submit_thread'] for s in d['spans'] if s['type']=='wait')
        assert not any(o['left_type']=='wait' and o['right_type']=='cp_ticket_residence' for o in d['overlaps'])
        assert sum(o['left_type']=='submit' and o['right_type']=='cp_ticket_residence' for o in d['overlaps']) == 120
        assert 'wait_on_submit_thread' in d['missing'] and 'flip_descriptor_identity' in d['missing']
        assert d['ticket_snapshots'][-1]['frame'] == 121
        subprocess.run([sys.executable,str(Path(__file__).with_name('extract.py')),str(binary),
            '--metadata',str(meta),'--out',str(a.out/(mode+'.json'))],check=True)
        # Corruption controls are separate derived data, never overwrite captures.
        badmeta = dict(metadata, lost=3, unmapped_or_unstable=2, window_complete=False)
        bad = analyze(events[1:], badmeta, 7)
        kinds = {i['kind'] for i in bad['issues']}
        assert {'truncated_record','serial_gap_duplicate_or_order','recorder_loss',
            'unmapped_or_unstable','partial_window','record_count_mismatch','end_without_begin'} <= kinds
        missing = analyze([e for e in events if e['kind'] != 522], metadata)
        assert sum(i['kind']=='enqueue_without_completion' for i in missing['issues']) == 120
        results[mode] = dict(records=len(events), tickets=120, waits=120,
            submit_cp_residence_overlaps=120, main_waits=0,
            binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
    # Hand-calculated known intersection: main wait [30,70] vs ticket [20,80]
    # is40ns. Two objects reuse ticket1; completion must not cross-match them.
    def row(ns, tid, kind, ident, obj, val=0):
        return dict(zip(FIELDS,(0,ns,tid,kind,ident,1,obj,val)))
    fixture = [row(10,1,512,1,9),row(20,2,521,1,55),row(25,2,521,1,66),
        row(30,1,514,2,55,7),row(70,1,515,2,55),row(80,3,522,1,55),
        row(85,3,522,1,66),row(90,1,513,1,9)]
    for i,e in enumerate(fixture,1): e['serial']=i
    md=dict(lost=0,unmapped_or_unstable=0,window_complete=True,persistence_verified=True,persisted_records=8)
    d=analyze(fixture,md)
    assert not d['issues']
    assert [t['residence_ns'] for t in d['tickets']]==[60,60]
    assert [o['overlap_ns'] for o in d['overlaps'] if o['left_type']=='wait']==[40,40]
    assert next(s for s in d['spans'] if s['type']=='wait')['on_submit_thread']
    (a.out/'deterministic-control.json').write_text(json.dumps(dict(events=fixture,analysis=d),indent=2)+'\n')
    cross = [row(10,1,512,1,9),row(20,2,521,1,55),row(30,1,513,1,9),
        dict(row(35,1,512,2,9),frame=2),row(80,3,522,1,55),dict(row(90,1,513,2,9),frame=2)]
    for i,e in enumerate(cross,1): e['serial']=i
    c=analyze(cross,dict(md,persisted_records=6))
    assert not c['issues']
    assert any(o['frame']==2 and o['right_frame']==1 and o['overlap_ns']==45 for o in c['overlaps'])
    assert c['frames'][0]['next_submit_entry_ns']==35 and c['frames'][1]['guest_frame_start_ns'] is None
    (a.out/'cross-epoch-control.json').write_text(json.dumps(dict(events=cross,analysis=c),indent=2)+'\n')
    result=dict(task='T2654',status='PASS',controls=results,deterministic_wait_overlap_ns=40,
        checks=['two original capture CLI runs','known bank source sequencing',
            'known main wait interval intersection','ticket object identity','cross-epoch next-submit overlap',
            'missing records/spans/completions','loss/unmapped/partial/truncated metadata'],
        limits=['bank main has no waits; waits are API worker cp_pending',
            'bank has no descriptors or submit_work probes (added later in T2624)',
            'deterministic main wait control is synthetic analysis input, not runtime evidence',
            'no physical capture, diagnosis, runtime changes or NRO'])
    (a.out/'tests.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS two bank controls and deterministic/error controls')


if __name__=='__main__': main()
