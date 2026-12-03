"""Compare late light-view windows in verified T2657 sessions."""
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys

root = Path(sys.argv[1])
results = {}
for label in ('r3', 'f4-v1-t2592'):
    base = root / 'out/t2657/collection' / label
    manifest = json.loads((base / 'manifest.sha256.json').read_text())
    path = next(base.rglob('t8-telemetry.log'))
    entry = next(e for e in manifest['files'] if e['local'].endswith('t8-telemetry.log'))
    data = path.read_bytes()
    assert entry['verified'] and entry['complete'] and len(data) == entry['bytes']
    assert hashlib.sha256(data).hexdigest() == entry['sha256']
    rows = {}
    for line in data.decode().splitlines():
        if 'SAMPLER seq=' not in line:
            continue
        prefix, body = line.split('SAMPLER ', 1)
        fields = dict(re.findall(r'(\w+)=([^ ]+)', body))
        fields['sampler_tick'] = re.search(r' tick=(\d+) ', prefix).group(1)
        rows[int(fields['seq'])] = fields
    windows = []
    # Same late windows used in T2667: endpoints 20,21,22.
    # Select by view region and stable frame cadence, never by CP outcome.
    for seq in range(19, 22):
        a, b = rows[seq], rows[seq + 1]
        clocks = {k: [int(a[k]), int(b[k])] for k in
                  ('clk_cpu_mhz', 'clk_gpu_mhz', 'clk_emc_mhz')}
        assert list(clocks.values()) == [[998, 998], [1007, 1007], [3200, 3200]]
        frames = int(b['frames']) - int(a['frames'])
        cp = int(b['R_ns']) - int(a['R_ns'])
        seconds = (int(b['sampler_tick']) - int(a['sampler_tick'])) / 1000
        windows.append(dict(first_seq=seq, last_seq=seq+1, seconds=seconds,
            frames=frames, cp_ns=cp, profile_R_ms_frame=cp / frames / 1e6,
            cp_ms_frame=int(b['cpu_cp_ms']) / frames,
            cp_interval_ms=int(b['cpu_cp_ms']),
            frame_elapsed_ms=(int(b['F_ns'])-int(a['F_ns']))/frames/1e6,
            frames_s=frames / seconds, clocks=clocks))
    costs = [w['cp_ms_frame'] for w in windows]
    frames = sum(w['frames'] for w in windows)
    results[label] = dict(run=path.parent.name, telemetry_sha256=entry['sha256'],
        windows=windows, frames=frames, seconds=sum(w['seconds'] for w in windows),
        cp_ms_frame=sum(w['cp_interval_ms'] for w in windows) / frames,
        profile_R_ms_frame=sum(w['cp_ns'] for w in windows) / frames / 1e6,
        window_min=min(costs), window_max=max(costs), window_sample_sd=statistics.stdev(costs),
        window_cv_percent=statistics.stdev(costs) / statistics.mean(costs) * 100)
control = results['f4-v1-t2592']; candidate = results['r3']
delta = control['cp_ms_frame'] - candidate['cp_ms_frame']
paired = [100 * (b['cp_ms_frame'] - a['cp_ms_frame']) / b['cp_ms_frame']
          for a, b in zip(candidate['windows'], control['windows'])]
def trimmed(session):
    windows = session['windows'][:-1]
    return sum(w['cp_interval_ms'] for w in windows) / sum(w['frames'] for w in windows)
trimmed_control, trimmed_candidate = trimmed(control), trimmed(candidate)
result = dict(sessions=results, reduction_ms_frame=delta,
    reduction_percent=delta / control['cp_ms_frame'] * 100,
    paired_window_reduction_percent=paired,
    sensitivity_without_final_interval=dict(r3_cp_ms_frame=trimmed_candidate,
        control_cp_ms_frame=trimmed_control,
        reduction_percent=100 * (trimmed_control-trimmed_candidate)/trimmed_control),
    ranges_overlap=max(candidate['window_min'],control['window_min']) <=
                   min(candidate['window_max'],control['window_max']),
    selection='seq19->22: three late intervals ending20,21,22 from T2667; same endpoint rule '
              'for both runs. Stable frame cadence, CP dispersion retained. User confirms same point/clocks.',
    conclusion='Ranges do not overlap locally, but R3 SD exceeds the mean delta and '
               'the final interval dominates the apparent reduction; not clearly above variability. '
               'Do not reopen T2628 or request physical diagnostics from these data.',
    limits='One sequential run each, three adjacent correlated windows, not independent trials. '
           'T2592 does not modify CP but CPU math changes can indirectly alter pacing/cache/scheduling. '
           'CP CPU uses end-row cpu_cp_ms / frame delta, never subtraction of these interval fields. '
           'R_ns is separately retained, with asynchronous present endpoints. No per-object claim.')
out = root / 'out/t2673/result.json'
out.write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
