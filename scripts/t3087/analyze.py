"""OFF control/F1 present wall costs over #834 complete intervals.

Usage: python scripts/t3087/analyze.py specs.json result.json
specs: {control|f1: {run_dir, alignment}}. Each alignment JSON contains
trace_sha256, telemetry_sha256, evidence (nonempty recorded joint-snapshot
source), and points [{seq, present_frame}]. A point means last completed
present at that SAMPLER snapshot. Never infer these points from FPS/order.
T3059 schema 1 alone cannot provide this bridge; absent bridge is ineligible.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

_path = Path(__file__).parents[1] / 't2677' / 'extract.py'
_spec = importlib.util.spec_from_file_location('windows834', _path)
windows834 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(windows834)
KEYS = ('present_ns', 'ticket_wait_ns', 'wait_gpu_idle_ns', 'other_ns')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def trace(path, successful=True):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    require(len(records) >= 2, 'missing trace header/footer')
    header, footer = records[0], records[-1]
    require(header.get('schema') == 1 and header.get('state') == 'recording', 'invalid header')
    require(footer.get('state') == 'closed', 'incomplete closure')
    rows = records[1:-1]
    require(footer['dropped'] == 0, 'trace losses')
    require(footer['frames'] == footer['retained'] == len(rows) <= header['capacity'], 'footer counts')
    by_id = {}
    for r in rows:
        require(type(r['frame']) is int and r['frame'] > 0 and r['frame'] not in by_id, 'duplicate/invalid frame')
        require(all(type(r[k]) is int and r[k] >= 0 for k in KEYS), 'invalid duration')
        require(r['present_ns'] == sum(r[k] for k in KEYS[1:]), 'unreconciled present')
        if successful: require(r['result'] == 0 and r['stage'] == 5, 'failed/incomplete present')
        require(r['ticket_overflow'] == 0, 'ticket losses')
        require(all(type(t['ticket']) is int and t['ticket'] > 0 and type(t['wait_ns']) is int and t['wait_ns'] >= 0 for t in r['tickets']), 'invalid ticket')
        require(sum(t['wait_ns'] for t in r['tickets']) == r['ticket_wait_ns'], 'unreconciled tickets')
        by_id[r['frame']] = r
    require(sorted(by_id) == list(range(1, len(rows) + 1)), 'frame gap')
    require(all(sum(r[k] for r in rows) == footer[k] for k in KEYS[:3]), 'footer totals')
    return by_id


def analyze(spec):
    try:
        run = Path(spec['run_dir'])
        telemetry = windows834.analyze(dict(run_dir=str(run), diagnostic='off'))
        require(telemetry['eligible'], '; '.join(telemetry['reasons']))
        path = run / 'present-waits.jsonl'
        rows = trace(path)
        alignment = json.loads(Path(spec['alignment']).read_text())
        require(alignment['trace_sha256'] == digest(path) and alignment['telemetry_sha256'] == telemetry['sha256'], 'alignment source hash mismatch')
        require(alignment.get('evidence'), 'missing recorded alignment evidence')
        points = {}
        for p in alignment['points']:
            require(type(p['seq']) is int and type(p['present_frame']) is int and 0 <= p['present_frame'] <= len(rows), 'invalid alignment point')
            require(p['seq'] not in points, 'ambiguous duplicate alignment')
            points[p['seq']] = p['present_frame']
        ordered = [points[k] for k in sorted(points)]
        require(ordered == sorted(set(ordered)), 'nonmonotonic alignment')
        result = []
        for w in telemetry['windows']:
            selected = []
            for interval in w['intervals']:
                seq = interval['seq']
                require(seq - 1 in points and seq in points, 'missing boundary alignment')
                a, b = points[seq - 1], points[seq]
                require(b - a == interval['frames'], 'present/SAMPLER frame mismatch')
                selected.extend(range(a + 1, b + 1))
            require(len(selected) == len(set(selected)) == w['frames'], 'overlapping frame alignment')
            totals = {k: sum(rows[f][k] for f in selected) for k in KEYS}
            result.append(dict(index=w['index'], start_tick=w['start_tick'], end_tick=w['end_tick'], frames=len(selected), seconds=w['seconds'], frame_ranges=[(points[i['seq']-1]+1, points[i['seq']]) for i in w['intervals']], totals_ns=totals, ms_frame={k: v / len(selected) / 1e6 for k, v in totals.items()}, boundary_discarded=w['boundary_discarded']))
        return dict(eligible=True, windows=result, telemetry=telemetry, trace_sha256=digest(path), alignment_sha256=digest(Path(spec['alignment'])), alignment_evidence=alignment['evidence'], limits='Host wall costs, not GPU execution; externally recorded joint snapshot required; complete intervals only')
    except (ValueError, KeyError, AssertionError, OSError, TypeError) as e:
        return dict(eligible=False, reasons=[str(e)])


def compare(sessions):
    if not all(sessions.get(k, {}).get('eligible') for k in ('control', 'f1')):
        return dict(eligible=False, reasons=['control and f1 must both be eligible'])
    a, b = (sessions[k]['windows'] for k in ('control', 'f1'))
    require([(w['index'], w['seconds'], [i['seconds'] for i in w['intervals']]) for w in sessions['control']['telemetry']['windows']] == [(w['index'], w['seconds'], [i['seconds'] for i in w['intervals']]) for w in sessions['f1']['telemetry']['windows']], 'different window geometry')
    # Compare interval geometry relative to each persisted marker, not absolute uptime.
    geometries = []
    for label in ('control', 'f1'):
        s = sessions[label]
        geometries.append([[(x['start_tick']-s['telemetry']['anchor']['tick_ms'], x['end_tick']-s['telemetry']['anchor']['tick_ms']) for x in w['boundary_discarded']] for w in s['windows']])
    require(geometries[0] == geometries[1], 'different boundary geometry')
    return dict(eligible=True, windows=[dict(index=x['index'], f1_minus_control_ms_frame={k:y['ms_frame'][k]-x['ms_frame'][k] for k in KEYS}) for x,y in zip(a,b)], limits='Descriptive deltas only; no automatic performance acceptance')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('specs', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    sessions = {k: analyze(v) for k,v in json.loads(args.specs.read_text()).items()}
    try:
        comparison = compare(sessions)
    except ValueError as e:
        comparison = dict(eligible=False, reasons=[str(e)])
    args.output.write_text(json.dumps(dict(sessions=sessions, comparison=comparison), indent=2)+'\n')
    raise SystemExit(0 if comparison['eligible'] else 2)
