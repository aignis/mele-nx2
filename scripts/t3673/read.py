"""Read retained T3657 CP evidence only; never infer OFF performance from it.

python scripts/t3673/read.py --input V:/masseffect/me1-sw2/out/t3657/collection --output V:/masseffect/me1-sw2/out/t3673
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

BASE = Path(__file__).resolve().parents[1]


def module(task):
    spec = importlib.util.spec_from_file_location('reader_' + task, BASE / task / 'read.py')
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = args.input
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    paths = {suffix: next(root.glob('*' + suffix)) for suffix in
             ('.segments.json', '.breakdown.json', '.profile.json', '.cpu.json', '.tickets.json')}
    load = lambda name: json.loads(paths[name].read_text())
    segments, breakdown, profile = (load(k) for k in ('.segments.json', '.breakdown.json', '.profile.json'))
    rows = lambda name: [json.loads(line) for line in (root / name).read_text().splitlines()]
    joint = rows('joint-main.jsonl')
    identity = joint[0]
    # T3299 supplies exactly the readers used by its integral join. T3449 uses
    # control.parse independently to distinguish acquisition failure from data.
    join = module('t3299')
    frame = join.frame_reader.read(root / 'frame-cpu-waits.jsonl')
    events = join.module('t3334').extract(root / 'joint-main.jsonl', paths['.tickets.json'])
    spec = importlib.util.spec_from_file_location('capture_control', BASE / 't3299/control.py')
    control = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(control)
    acquisition = control.parse((root / 'emergency.log').read_text(), identity['capture'], identity['generation'])
    phases = [r for r in acquisition['rows'] if r['event'] == 'phase']
    drain = next(r for r in phases if r['phase'] == 4)
    failed = next(r for r in phases if r['phase'] == 6)
    acquisition['original_final_phase'] = failed
    acquisition['drain_timeout_ms'] = failed['ms'] - drain['ms']
    acquisition['reader_limit'] = 'T3449/T3299 control parser expects CLOSED=5; original FAILED=6 yields record_incomplete. Original error=116 and acquisition_success=0 remain authoritative.'
    exporter = module('t3157')
    validated = exporter.analyze(breakdown)
    names = exporter.NAMES
    frequency = breakdown['frequency_hz']
    assert validated['status'] == 'COMPLETE'
    for metric in ('ticks', 'wall_ns'):
        assert sum(sum(row['scope'][i][metric] for row in breakdown['opcodes']) +
                   breakdown['unattributed_scope'][i][metric] for i in range(len(names))) == sum(b[metric] for b in breakdown['scope'])
    clock = join.module('t3318').read(root / 'joint-main.jsonl', paths['.segments.json'])
    present = rows('present-waits.jsonl')
    ticket_reports = []
    for ticket in (2671, 2672, 2673):
        raw = next(t for t in segments['tickets'] if t['ticket'] == ticket)
        selected = [s for s in segments['segments'] if s['ticket'] == ticket and s['kind'] == 0]
        assert len(selected) == 2 and all(s['closed'] and s['cpu_valid'] and not s['partial'] for s in selected)
        ops = [r for r in breakdown['opcodes'] if r['ticket'] == ticket]
        bins = [dict(name=name, cpu_ms=sum(r['scope'][i]['ticks'] for r in ops)*1000/frequency,
                     wall_ms=sum(r['scope'][i]['wall_ns'] for r in ops)/1e6,
                     calls=sum(r['scope'][i]['calls'] for r in ops)) for i, name in enumerate(names)]
        counts = next(r for r in profile['ticket_counts'] if r['ticket'] == ticket)
        pres = [r for r in present if any(t['ticket'] == ticket for t in r.get('tickets', []))]
        total_cpu = sum(b['cpu_ms'] for b in bins)
        ticket_reports.append(dict(ticket=ticket, segments_source=paths['.segments.json'].name,
            cpu_ms=raw['known_cpu_ns']/1e6, resumed_wall_ms=raw['resumed_wall_ns']/1e6,
            latency_ms=raw['latency_ns']/1e6,
            resumed_wall_minus_cpu_ms=(raw['resumed_wall_ns']-raw['known_cpu_ns'])/1e6,
            wall_minus_cpu_limit='Net nonexecuting time, endpoint noise included; not an identified wait reason.',
            scope_cpu_ms=total_cpu, scopes=bins, scopes_source=paths['.breakdown.json'].name,
            opcode_table_cpu_minus_segment_cpu_ms=total_cpu-raw['known_cpu_ns']/1e6,
            packet_count=counts['packets'], profile_draw_count=counts['draws'],
            breakdown_draw_count=sum(r['draw_calls'] for r in ops),
            profile_source=paths['.profile.json'].name,
            presentation=pres, presentation_source='present-waits.jsonl',
            presentation_limit='Host wait for CP ticket, not CP sleeping or GPU execution; never added to CP CPU.',
            top_opcodes=sorted([dict(opcode=r['opcode'], route=r['route'], packets=r['packets'],
                               cpu_ms=sum(b['ticks'] for b in r['scope'])*1000/frequency) for r in ops],
                               key=lambda r: -r['cpu_ms'])[:6]))
    manifest = json.loads((root / 'manifest.sha256.json').read_text())
    files = []
    for record in manifest['files']:
        path = root / Path(record['remote']).name
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        files.append(dict(path=str(path), bytes=len(data), sha256=digest,
                          collected_verified=record['verified'],
                          matches_collection=len(data)==record['bytes'] and digest==record['sha256']))
    assert all(f['matches_collection'] and f['collected_verified'] for f in files)
    global_bins = [dict(name=n, cpu_ms=b['ticks']*1000/frequency, wall_ms=b['wall_ns']/1e6)
                   for n,b in zip(names,breakdown['scope'])]
    result = dict(task='T3673', repository_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
        identity=identity, units='CPU ticks converted using 31250000 Hz; wall nanoseconds / 1e6',
        inputs=files, tickets=ticket_reports, global_scopes=global_bins,
        segment_global=segments['global'], breakdown_validated=validated['status'],
        breakdown_draw_identity_count=sum(bool(i['draw']) for i in breakdown['identities']),
        frame_report=frame, original_events=events, acquisition_control=acquisition, common_clock=clock,
        joint_footer=joint[-1], tickets_receipt=load('.tickets.json'), profile_metadata=profile['metadata'],
        cp_data_usable=True, integral_capture_closed=False,
        conclusion_79_ms=dict(work_ms=None, wait_ms=None,
            reason='No uninstrumented CP decomposition of the ~79 ms target is recorded. Profiled ticket CPU is 365.682..377.823 ms; instrumentation alone is ~124 ms/ticket. Never rescale or subtract a global overhead correction.',
            main_cpu_ms=[f['main_cpu_ns']/1e6 for f in frame['frames']],
            main_limit='80.459/92.081/83.660 ms are main-thread CPU between C0..C3, not CP work or frame wall.'),
        missing=['Successful coordinator DRAIN/CLOSED receipt; observed failure after 10004 ms, acquisition_success=0.',
                 'Draw identities and draw-time attribution: profile counts 7820 draws, breakdown has none; zero draw scope is not zero draw cost.',
                 'Reliable main wait split for first two intervals: negative exclusive wait wall-minus-CPU rejected by T3191.',
                 'Complete interval common-clock containment; inspect common_clock issues, do not clip CPU spans.',
                 'Integral renderer/image/scene and NRO identity gates from T3299 are not accredited by CP JSON alone.'],
        limits=['Three tickets and C0..C3 have different boundaries; first selected ticket ends before C0.',
                'Raw breakdown and resumed-segment scopes have a small measured boundary discrepancy; both preserved.',
                'Packet and draw scopes are exclusive; nested textures/rest/instrumentation are separate bins.',
                'Profile opcode_time_coverage=0 and omitted_detail_events are intentional mode-6 omissions; not exporter loss.',
                'No new acquisition, source/NRO modification, FTP or overhead correction performed.'])
    (out / 'receipt.json').write_text(json.dumps(result, indent=2)+'\n')
    print('validated',validated['status'],'acquisition',acquisition['status'],'clock',clock['eligible'])
    for t in ticket_reports:
        print(t['ticket'], 'CPU/wall/netoff', t['cpu_ms'],t['resumed_wall_ms'],t['resumed_wall_minus_cpu_ms'],
              [(b['name'],round(b['cpu_ms'],6)) for b in t['scopes'] if b['cpu_ms']])
    print('clock issues',clock['issues'])


if __name__ == '__main__':
    main()
