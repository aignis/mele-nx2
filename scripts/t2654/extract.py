"""T2624 little-endian 8*u64 capture analysis; no runtime dependencies.

Usage: python extract.py <flip-trace-120.bin> --metadata <json> --out <json>
Intervals are wrapper elapsed, never inferred CPU blocking or GPU execution.
"""
import argparse
import bisect
import collections
import hashlib
import json
from pathlib import Path
import struct

FIELDS = ('serial', 'ns', 'tid', 'kind', 'id', 'frame', 'object', 'value')
PAIRS = {512: (513, 'submit'), 514: (515, 'wait'),
         516: (517, 'acquire'), 518: (519, 'present'),
         523: (524, 'present_job'), 530: (531, 'submit_work')}
REASONS = dict(enumerate(['api_mutex', 'api_admission', 'api_completion',
    'vo_mutex', 'equeue', 'vblank', 'cp_pending', 'cp_idle', 'present_slot',
    'bridge_mutex', 'render_mutex'], 1))


def read(path):
    data = Path(path).read_bytes()
    return [dict(zip(FIELDS, row)) for row in struct.iter_unpack('<8Q', data[:len(data)//64*64])], len(data) % 64


def analyze(events, metadata, trailing=0):
    issues = []
    def issue(kind, **detail):
        issues.append(dict(kind=kind, **detail))
    if trailing:
        issue('truncated_record', bytes=trailing)
    serials = [e['serial'] for e in events]
    if serials != list(range(1, len(events)+1)):
        issue('serial_gap_duplicate_or_order')
    if metadata.get('lost', 0):
        issue('recorder_loss', count=metadata['lost'])
    if metadata.get('unmapped_or_unstable', 0):
        issue('unmapped_or_unstable', count=metadata['unmapped_or_unstable'])
    for key in ('lost', 'unmapped_or_unstable', 'window_complete', 'persistence_verified'):
        if key not in metadata:
            issue('metadata_absent', field=key)
    if not metadata.get('window_complete', False):
        issue('partial_window')
    if not metadata.get('persistence_verified', False):
        issue('persistence_unverified')
    if metadata.get('persisted_records') != len(events):
        issue('record_count_mismatch', expected=metadata.get('persisted_records'), actual=len(events))
    opened, spans = {}, []
    reverse = {v[0]: k for k, v in PAIRS.items()}
    roots = collections.defaultdict(set)
    for e in events:
        if not e['frame']:
            issue('unmapped_frame', serial=e['serial'])
        if e['kind'] == 512:
            roots[e['frame']].add(e['tid'])
        if e['kind'] in PAIRS:
            key = (e['tid'], e['id'], e['kind'])
            if key in opened:
                issue('duplicate_begin', serial=e['serial'])
            opened[key] = e
        elif e['kind'] in reverse:
            begin = opened.pop((e['tid'], e['id'], reverse[e['kind']]), None)
            if begin is None:
                issue('end_without_begin', serial=e['serial'])
                continue
            if e['ns'] < begin['ns'] or e['object'] != begin['object'] or e['frame'] != begin['frame']:
                issue('invalid_span', serial=e['serial'])
                continue
            spans.append(dict(type=PAIRS[begin['kind']][1], tid=e['tid'], id=e['id'],
                frame=e['frame'], object=e['object'], start_ns=begin['ns'], end_ns=e['ns'],
                duration_ns=e['ns']-begin['ns'], argument=begin['value'], result=e['value']))
    for e in opened.values():
        issue('begin_without_end', serial=e['serial'])
    cpu_index = collections.defaultdict(list)
    for e in events:
        if e['kind'] == 529:
            cpu_index[e['object'], e['tid']].append(e)
    for s in spans:
        s['on_submit_thread'] = s['tid'] in roots[s['frame']]
        if s['type'] == 'wait':
            s['reason'] = REASONS.get(s['argument'], 'outer_wait_'+str(s['argument']-256) if s['argument'] >= 256 else 'unknown')
            s['cpu_samples'] = [dict(ns=e['ns'], cpu_ns=e['value'], wait_kind=e['id'])
                for e in cpu_index[s['id'], s['tid']]]
    # Ticket identity includes the GPU object. Completion is an upper bound on
    # queue residence, not a CP execution-start timestamp.
    queues, tickets = {}, []
    snapshots = []
    for e in events:
        key = (e['object'], e['id'])
        if e['kind'] == 521:
            if key in queues:
                issue('duplicate_ticket', serial=e['serial'])
            queues[key] = e
        elif e['kind'] == 522:
            b = queues.pop(key, None)
            if b is None:
                issue('completion_without_enqueue', serial=e['serial'])
            elif b['ns'] > e['ns'] or b['frame'] != e['frame']:
                issue('invalid_ticket_mapping', serial=e['serial'])
            else:
                tickets.append(dict(object=e['object'], ticket=e['id'], frame=e['frame'],
                    enqueue_tid=b['tid'], completion_tid=e['tid'], start_ns=b['ns'], end_ns=e['ns'],
                    residence_ns=e['ns']-b['ns']))
        elif e['kind'] == 520:
            snapshots.append(dict(ns=e['ns'], frame=e['frame'], tid=e['tid'], object=e['object'],
                issued=e['id'], completed=e['value'], semantics='snapshot at next submission; not frame start'))
    for e in queues.values():
        issue('enqueue_without_completion', serial=e['serial'])
    overlaps = []
    targets = sorted([s for s in spans if s['type'] in
        ('present_job', 'acquire', 'present', 'submit_work')] +
        [dict(t, type='cp_ticket_residence', tid=t['completion_tid']) for t in tickets],
        key=lambda s:s['start_ns'])
    starts = [s['start_ns'] for s in targets]
    max_ends = []
    for s in targets:
        max_ends.append(max(s['end_ns'], max_ends[-1] if max_ends else 0))
    for a in spans:
        if a['type'] not in ('submit', 'wait'):
            continue
        lo = bisect.bisect_right(max_ends, a['start_ns'])
        hi = bisect.bisect_left(starts, a['end_ns'])
        for b in targets[lo:hi]:
            if a['tid'] == b['tid'] or b['type'] not in ('cp_ticket_residence', 'present_job', 'acquire', 'present', 'submit_work'):
                continue
            n = min(a['end_ns'], b['end_ns']) - max(a['start_ns'], b['start_ns'])
            if n > 0:
                overlaps.append(dict(frame=a['frame'], right_frame=b['frame'], left_type=a['type'], left_id=a['id'],
                    left_tid=a['tid'], right_type=b['type'], right_tid=b['tid'], overlap_ns=n))
    missing = []
    for typ in ('submit', 'wait', 'acquire', 'present', 'submit_work'):
        if not any(s['type'] == typ for s in spans):
            missing.append(typ)
    if not any(s['type'] == 'wait' and s['on_submit_thread'] for s in spans):
        missing.append('wait_on_submit_thread')
    descriptors = [dict(frame=e['frame'], ns=e['ns'], tid=e['tid'],
        port_generation=e['object'], flip_sequence=e['id'], buffer_index=e['value']) for e in events if e['kind'] == 533]
    if not descriptors:
        missing.append('flip_descriptor_identity')
    frames=[]
    submits=sorted((s for s in spans if s['type']=='submit'),key=lambda s:s['start_ns'])
    for i,s in enumerate(submits):
        frames.append(dict(capture_epoch=s['frame'], submit_span_id=s['id'], tid=s['tid'],
            submit_entry_ns=s['start_ns'], submit_exit_ns=s['end_ns'],
            next_submit_entry_ns=submits[i+1]['start_ns'] if i+1<len(submits) else None,
            guest_frame_start_ns=None))
    return dict(schema=1, records=len(events), issues=issues, missing=missing, frames=frames,
        counts=dict(collections.Counter(s['type'] for s in spans)), spans=spans,
        tickets=tickets, ticket_snapshots=snapshots, overlaps=overlaps,
        descriptors=descriptors, auxiliary_events=[e for e in events if e['kind'] in (525,526,527,528,532)],
        limits=['capture frame is submission epoch, never a guest frame-start marker',
            'submit-thread classification uses frame root TID; frame0 has no main identity',
            'elapsed wait is not blocked CPU; only explicit CPU samples measure CPU',
            'ticket residence includes queueing and execution; no CP execution-start probe',
            'cross-thread time intersection demonstrates temporal overlap, not causality',
            'loss, partial spans and missing probes prevent complete accounting; no physical cause inferred'])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('binary', type=Path); p.add_argument('--metadata', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); a = p.parse_args()
    events, trailing = read(a.binary)
    result = analyze(events, json.loads(a.metadata.read_text()), trailing)
    result['input'] = dict(binary=str(a.binary.resolve()), metadata=str(a.metadata.resolve()),
        sha256=hashlib.sha256(a.binary.read_bytes()).hexdigest())
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('records','counts','missing')}), 'issues=',len(result['issues']))


if __name__ == '__main__':
    main()
