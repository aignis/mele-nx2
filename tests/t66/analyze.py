#!/usr/bin/env python3
# Offline T684 telemetry analysis. No console access or runtime changes.
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import re

def parse(path):
    batches = collections.defaultdict(dict)
    identity = set()
    for number, line in enumerate(path.read_text().splitlines(), 1):
        match = re.search(r' (LIFT_AUDIO_[A-Z0-9_]+) ', line)
        if not match or match[1] == 'LIFT_AUDIO_EVENT':
            continue
        fields = dict(re.findall(r'([A-Za-z0-9_]+)=([^ ]+)', line))
        identity.add((fields.pop('build'), fields.pop('run')))
        for key, value in fields.items():
            try:
                fields[key] = int(value)
            except ValueError:
                pass
        key = (match[1].removeprefix('LIFT_AUDIO_'),
               fields.get('slot', fields.get('port', -1)), fields.get('op', ''))
        # 3D_OPEN must be keyed by Audio3d port, not linked AudioOut slot.
        if key[0] == '3D_OPEN':
            key = (key[0], fields['port'], '')
        batch = batches[fields['batch']]
        assert key not in batch, (number, key)
        batch[key] = fields
    assert len(identity) == 1, identity
    for batch, rows in batches.items():
        assert ('STATS', -1, '') in rows, batch
        assert len({r['ms'] for r in rows.values()}) == 1, batch
        if any(k[0] == 'SOURCE' for k in rows):
            assert ('CLOCK', -1, '') in rows, batch
        for key, row in rows.items():
            if key[0] == '3D_OPEN':
                for op in ('bed', 'advance', 'push'):
                    assert ('3D_CLOCK', row['port'], op) in rows, (batch, op)
                assert ('SOURCE', row['slot'], '') in rows, batch
    return dict(sorted(batches.items())), next(iter(identity))

def analyze(batches):
    result = []
    for (a, left), (b, right) in zip(list(batches.items()), list(batches.items())[1:]):
        assert b == a + 1, (a, b)
        def get(rows, kind, slot=-1, op=''):
            return rows.get((kind, slot, op), {})
        before, after = get(left, 'STATS'), get(right, 'STATS')
        dt = (after['ms'] - before['ms']) / 1000
        assert dt > 0
        row = dict(a=a, b=b, dt_s=dt)
        def diff(kind, field, slot=-1, op=''):
            lo, hi = get(left, kind, slot, op), get(right, kind, slot, op)
            if not lo or not hi:
                return None
            delta = hi[field] - lo[field]
            assert delta >= 0, (a, b, kind, field)
            return delta
        for field in ('underrun', 'zero_frames', 'pop_frames', 'errors', 'append', 'release'):
            row[field] = diff('STATS', field)
        for field in ('releases', 'gaps', 'gap_ns', 'late_2period', 'q_zero',
                      'q_low', 'q_ready', 'empty', 'empty_mid', 'empty_active', 'hold'):
            row['clock_' + field] = diff('CLOCK', field)
        row['release_mean_ms'] = (row['clock_gap_ns'] / row['clock_gaps'] / 1e6
                                 if row['clock_gaps'] else None)
        stable = True
        live = []
        for slot in (0, 1):
            lo, hi = get(left, 'PORT', slot), get(right, 'PORT', slot)
            same = bool(lo and hi and all(lo[k] == hi[k] for k in
                                         ('open', 'close', 'hz', 'len', 'fmt')))
            # Slot absent at both boundaries is inactive; transitions are excluded.
            if not lo and not hi:
                same = True
            stable &= same
            if lo and hi and lo['open'] > lo['close'] and hi['open'] > hi['close']:
                live.append(slot)
            row[f's{slot}_stable'] = same
            for field in ('frames', 'accepted', 'popped_frames', 'played_frames',
                          'calls', 'gap_ns', 'gaps', 'call_ns', 'full_retries',
                          'mutex_retries', 'q_unknown'):
                value = diff('SOURCE', field, slot)
                row[f's{slot}_' + field] = value
                if field in ('accepted', 'popped_frames', 'played_frames'):
                    row[f's{slot}_{field}_fps'] = value / dt if value is not None else None
            for field in ('accepted', 'popped_frames', 'played_frames'):
                row[f's{slot}_end_' + field] = get(right, 'SOURCE', slot).get(field)
            source = get(right, 'SOURCE', slot)
            row[f's{slot}_active_end'] = source.get('active')
            row[f's{slot}_queued_end_frames'] = (source['accepted'] - source['popped_frames']
                                                  if source else None)
            row[f's{slot}_inflight_end_frames'] = (source['popped_frames'] - source['played_frames']
                                                    if source else None)
        row['phase'] = ('transition' if not stable else
                        'overlap' if live == [0, 1] else
                        'audio3d_only' if live == [1] else
                        'slot0_only' if live == [0] else 'startup')
        lo, hi = get(left, '3D_OPEN', 0), get(right, '3D_OPEN', 0)
        row['linked_stable'] = bool(lo and hi and all(lo[k] == hi[k] for k in
                   ('opens', 'open_ns', 'grain', 'depth', 'buffer_mode', 'slot', 'audioout_handle')))
        for op in ('bed', 'advance', 'push'):
            for field in ('frames', 'call_ns', 'calls', 'late_1period', 'errors'):
                value = diff('3D_CLOCK', field, 0, op)
                row[op + '_' + field] = value
                if field == 'frames':
                    row[op + '_fps'] = value / dt if value is not None else None
        advance = get(right, '3D_CLOCK', 0, 'advance')
        push = get(right, '3D_CLOCK', 0, 'push')
        row['mixed_backlog_end_frames'] = advance['frames'] - push['frames'] if push else None
        row['push_minus_accepted_end_frames'] = (push['frames'] -
                 get(right, 'SOURCE', hi['slot'])['accepted'] if hi else None)
        result.append(row)
    return result

def summarize(rows):
    output = {}
    for phase in sorted({r['phase'] for r in rows}):
        selected = [r for r in rows if r['phase'] == phase]
        seconds = sum(r['dt_s'] for r in selected)
        totals = {k: sum(r[k] or 0 for r in selected) for k in (
            'underrun', 'zero_frames', 'clock_releases', 'clock_gap_ns', 'clock_gaps',
            'clock_q_zero', 'clock_q_ready', 'clock_empty_active', 'clock_empty_mid',
            'clock_late_2period', 'bed_frames', 'advance_frames', 'push_frames',
            's0_accepted', 's1_accepted', 's0_played_frames', 's1_played_frames',
            's0_full_retries', 's1_full_retries', 's0_call_ns', 's1_call_ns',
            'push_call_ns', 'advance_call_ns', 'bed_call_ns')}
        output[phase] = dict(partial_deltas=(phase == 'transition'), intervals=[f"{r['a']}->{r['b']}" for r in selected],
            dt_s=seconds, totals=totals,
            s0_accepted_fps=totals['s0_accepted']/seconds,
            s1_accepted_fps=totals['s1_accepted']/seconds,
            release_mean_ms=totals['clock_gap_ns']/totals['clock_gaps']/1e6
                if totals['clock_gaps'] else None)
    # Missing boundary records are unknown, not zero production. No transition rates.
    for key in ('s0_accepted_fps', 's1_accepted_fps'):
        if 'transition' in output:
            output['transition'][key] = None
    return output

def window(rows, a, b):
    selected = [r for r in rows if a <= r['a'] and r['b'] <= b]
    assert len(selected) == b-a
    return summarize(selected)

def main():
    parser = argparse.ArgumentParser(description=(
        'Difference complete T684 snapshots by port; exclude lifecycle transitions. '
        'Use --verify-run66 for the supplied physical run regression.'))
    parser.add_argument('run', type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--verify-run66', action='store_true')
    args = parser.parse_args()
    path = args.run / 't8-telemetry.log'
    batches, identity = parse(path)
    rows = analyze(batches)
    phases = summarize(rows)
    if args.verify_run66:
        assert len(batches) == 44 and len(rows) == 43
        assert identity == ('f42a970d921f36a0200e5cae99b00e83', 'b798d43f3286cc8f8119abd2006f69b9')
        assert sum(r['underrun'] for r in rows) == 137
        assert all(not r['clock_late_2period'] for r in rows)
        assert phases['audio3d_only']['totals']['underrun'] == 137
        assert phases['overlap']['totals']['underrun'] == 0
        assert all(not r['s0_q_unknown'] and not r['s1_q_unknown'] for r in rows)
        assert all(r['push_minus_accepted_end_frames'] == 0 for r in rows if r['linked_stable'])
        assert all(r['mixed_backlog_end_frames'] in (2048,3072) for r in rows if r['linked_stable'])
        assert all(not r['errors'] and not r['bed_errors'] and not r['advance_errors']
                   and not r['push_errors'] for r in rows)
    standalone = [r for r in rows if r['phase'] == 'audio3d_only']
    no_full = [r for r in standalone if r['s1_full_retries'] == 0]
    no_full_stats = dict(intervals=[f"{r['a']}->{r['b']}" for r in no_full],
        seconds=sum(r['dt_s'] for r in no_full),
        underruns=sum(r['underrun'] for r in no_full),
        zero_frames=sum(r['zero_frames'] for r in no_full),
        source_call_ms=sum(r['s1_call_ns'] for r in no_full)/1e6,
        push_call_ms=sum(r['push_call_ns'] for r in no_full)/1e6)
    if args.verify_run66:
        assert no_full_stats['underruns'] == 82
        assert len(no_full) == 4
        assert all(not r['s1_mutex_retries'] for r in no_full)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == '5ae02354381f17e0f7d3a1412707368572220fa14e779ac08ddde34f738f9388'
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'intervals.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    evidence = dict(input=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        build=identity[0], run=identity[1], batches=len(batches), phases=phases, intervals=rows,
        no_full_retry_intervals=no_full_stats,
        windows={f'{a}->{b}':window(rows,a,b) for a,b in
                 [(2,11),(12,16),(17,30),(25,26),(30,37),(37,38),(39,44)]},
        interpretation={
          'supported': 'In complete Audio3d-only intervals the supply reaching the ring is deficient or irregular. Bed/Advance and Push/accepted move together, with bounded 2-3 block mixed backlog. 82 empties occur in four intervals with zero full/mutex retries and only milliseconds of completed Push work. Sustained backend full-queue blocking cannot explain these intervals.',
          'not_proven': 'This localizes the dominant symptom before native submit, not a specific guest scheduler, Audio3d algorithm, or upstream bug. Counters cannot identify who delayed Bed/Advance, earlier Push return, HLE dispatch, or guest rescheduling.',
          'backpressure': 'Full retries are repeated failed enqueue attempts, not lost blocks or underruns. High counts occur in healthy slot0/steady Audio3d intervals too. They prove finite-ring flow control, not starvation causality.',
          'consumer': 'late_2period=0 excludes observed release gaps over 42.667 ms only. Mean release cadence remains 21.333 ms. It neither guarantees every deadline nor excludes short scheduling jitter.',
          'overlap': 'Global mix_pop succeeds if any port supplies PCM. Slot0 masks slot1 shortages during overlap; source played frames cannot be summed as wall-clock audio duration.',
          'outlier': '37->38 has one underrun, 12288 zero frames and 754.278 ms completed Push duration versus 424.755 ms native submit. The cumulative Push max rises to 328.866 ms in this interval; uninstrumented Push work or preemption remains possible for this event.',
          'next_minimal_test': 'Keep buffers/cadence/mixing unchanged. Replay T684 cadence using run66 no-retry interval 25->26 (192 blocks of 1024 frames over 5.252 s) versus 48 kHz control; this verifies consequence only. For physical cause, add bounded in-memory timestamps on Bed/Advance/Push entry/exit plus HLE-dispatch wait and native-submit full-wait time, sampled on empty with thread id. Separate guest end-to-next-entry delay from in-Push delay, especially the 329 ms outlier. No per-block SD writes.',
          't689': 'Consistent with supplied T689 result: no demonstrated upstream Audio3d difference explains starvation; do not alter granularity, PortAdvance/Push semantics or buffers from these aggregates.'
        },
        limits=['Snapshots are not atomic; ongoing calls skew interval durations/counters.',
                'Transition intervals excluded from stable-port summaries.',
                'Maxima are cumulative, never interval maxima.',
                'Overlapping source frames must not be added as device duration.',
                'No event timestamps connecting full retries to individual empties.',
                'No final=1 batch: final interval ends at last complete audio snapshot.'])
    (args.out / 'evidence.json').write_text(json.dumps(evidence, indent=2) + chr(10))
    print(json.dumps(dict(batches=len(batches), sha256=evidence['sha256'], phases=phases), indent=2))
    print('RUN66_INTERVAL_ANALYSIS_PASS' if args.verify_run66 else 'ANALYSIS_COMPLETE')

if __name__ == '__main__':
    main()
