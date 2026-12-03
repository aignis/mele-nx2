"""Reduce eight paired bridge windows from retained raw snapshots and clock reads."""
from pathlib import Path
import collections
import hashlib
import importlib.util
import json
import re
import statistics

R = Path('V:/masseffect/me1-sw2')
O = R / 'out/t2631'


def spread(values):
    mean = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else None
    return dict(n=len(values), mean=mean, median=statistics.median(values),
                sd=sd, min=min(values), max=max(values),
                cv_percent=100 * sd / abs(mean) if mean and sd is not None else None)


def clocks(rows):
    observed = collections.defaultdict(list)
    for row in rows:
        key = None
        for line in row['observed'].splitlines():
            if line.startswith(('CPU:', 'GPU_DEVFREQ:', 'THERMAL:')):
                key = line
            elif key and re.fullmatch(r'-?\d+', line):
                observed[key].append(int(line))
                key = None
    return {key: dict(readings=len(values), min=min(values), max=max(values),
                      mean_observed=statistics.mean(values),
                      counts=dict(sorted(collections.Counter(values).items())))
            for key, values in observed.items()}


spec = importlib.util.spec_from_file_location('reducer', O / 'pair-run-0-off/analyze.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
recipe = json.loads((R / 'out/t2629/measurement-recipe.json').read_text())
windows = []
inputs = {}
for i in range(16):
    mode = 'off' if i % 2 == 0 else 'on'
    d = O / f'pair-run-{i}-{mode}'
    result = json.loads((d / 'result.json').read_text())
    assert result['failure'] is None, str(d)
    assert result['binary']['sha256'] == recipe['binaries'][mode]['sha256']
    rows = [json.loads(line) for line in (d / 'snapshots.jsonl').read_text().splitlines()]
    by_label = {row['label']: row for row in rows}
    assert by_label['stabilization-end']['host_monotonic'] - by_label['stabilization-start']['host_monotonic'] >= 30
    assert all(row['witness']['logical_map'] == 'MapNOR01' and
               row['witness']['transform_hex'] == '0058a2c56b002746d8ed0cc7000000000040000000000000'
               for row in rows)
    window = mod.delta(by_label['window-1-start'], by_label['window-1-end'])
    clock_rows = [json.loads(line) for line in (d / 'clocks.jsonl').read_text().splitlines()]
    assert clock_rows
    perf = (d / 'perf.stderr').read_text()
    counts = re.search(r'Samples recorded:\s*(\d+)\. Samples lost:\s*(\d+)\.', perf)
    assert counts and int(counts[1]) > 0 and int(counts[2]) == 0, perf
    total_cpu = sum(row['cpu_ms_frame'] for row in window['threads'].values())
    window.update(index=i, mode=mode, binary_sha256=result['binary']['sha256'],
                  total_cpu_ms_frame=total_cpu, clocks=clocks(clock_rows),
                  samples_recorded=int(counts[1]), samples_lost=int(counts[2]),
                  snapshot_path=str(d / 'snapshots.jsonl'),
                  clock_path=str(d / 'clocks.jsonl'), perf_report_path=str(d / 'perf-report.txt'))
    windows.append(window)
    for name in ['result.json', 'snapshots.jsonl', 'clocks.jsonl', 'perf.stderr', 'perf-report.txt', 'symbols.json', 'thor-manifest.json']:
        path = d / name
        inputs[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()

pairs = []
for off, on in zip(windows[::2], windows[1::2]):
    reduction = lambda key: 100 * (1 - on['cpu_ms_frame'][key] / off['cpu_ms_frame'][key])
    pairs.append(dict(pair=off['index'] // 2,
                      main_cpu_ms_frame_off=off['cpu_ms_frame']['main'],
                      main_cpu_ms_frame_on=on['cpu_ms_frame']['main'],
                      cpu_reduction_percent=reduction('main'),
                      draw_submit_cpu_reduction_percent=reduction('draw-submit'),
                      total_cpu_reduction_percent=100 * (1 - on['total_cpu_ms_frame'] / off['total_cpu_ms_frame']),
                      submitflip_off=off['submitflip_s'], submitflip_on=on['submitflip_s'],
                      submitflip_change_percent=100 * (on['submitflip_s'] / off['submitflip_s'] - 1)))

by_mode = {}
for mode in ['off', 'on']:
    rows = [w for w in windows if w['mode'] == mode]
    by_mode[mode] = dict(main_cpu_ms_frame=spread([w['cpu_ms_frame']['main'] for w in rows]),
                         draw_submit_cpu_ms_frame=spread([w['cpu_ms_frame']['draw-submit'] for w in rows]),
                         total_cpu_ms_frame=spread([w['total_cpu_ms_frame'] for w in rows]),
                         submitflip_s=spread([w['submitflip_s'] for w in rows]),
                         frames=sum(w['flips'] for w in rows), seconds=sum(w['seconds'] for w in rows),
                         samples_recorded=sum(w['samples_recorded'] for w in rows), samples_lost=0)

result = dict(task='T2631', status='MEASURED_NOT_ACCEPTED', windows=windows, pairs=pairs, by_mode=by_mode,
              paired_cpu_reduction_percent=spread([p['cpu_reduction_percent'] for p in pairs]),
              paired_draw_submit_cpu_reduction_percent=spread([p['draw_submit_cpu_reduction_percent'] for p in pairs]),
              paired_total_cpu_reduction_percent=spread([p['total_cpu_reduction_percent'] for p in pairs]),
              paired_submitflip_change_percent=spread([p['submitflip_change_percent'] for p in pairs]),
              input_sha256=inputs,
              limits=['SubmitFlip requests are not rendered FPS; Thor path has no real renderer.',
                      'Main thread is process PID; slot15 is labelled draw-submit by the existing reader.',
                      'Typed map and pawn/controller transform match; no independent camera/framebuffer equivalence proof.',
                      'Clock frequencies vary; readings are periodic observations, not residency-weighted means. Thermal sensors include unlabelled/invalid values.',
                      'Read-only boundary snapshots are sequential, not atomic; observer duration retained per window.',
                      'simpleperf samples all enumerated process TIDs. CPU/frame uses schedstat deltas, not sampled PCs or blocked-time inference.',
                      'No HLE/lookup calls per frame: retired TLS counters unavailable; null is not zero.',
                      'Eight adjacent OFF/ON pairs in one session; temporal drift and frequency changes limit attribution. No automatic acceptance.',
                      'T2629 uses the F4 CPU-only Thor path. New physical F4-V1 reference does not alter this previously authorized OFF/ON experiment. No Switch extrapolation.'])
(O / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key.startswith('paired_') or key == 'by_mode'}, indent=2))
