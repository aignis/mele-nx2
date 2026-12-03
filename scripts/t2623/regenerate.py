"""Reproduce T2623 reduction and regressions, offline; retain T2621 originals."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

p = argparse.ArgumentParser()
p.add_argument('root', type=Path, help='Persistent project root containing out/')
a = p.parse_args()
root = a.root.resolve()
out = root / 'out/t2623'
out.mkdir(parents=True, exist_ok=True)
extract = Path(__file__).resolve().parents[1] / 't2620/extract.py'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
originals = [root / 'out/t2621' / n for n in ['flip-analysis.json', 'v1-analysis.json', 'summary.json']]
before = {str(p): sha(p) for p in originals}
results = {}
for label, rel in [('flip', 't2621/collection/flip'), ('v1', 't2621/collection/v1'), ('f4', 't2491/collection')]:
    target = out / (label + '-analysis.json')
    subprocess.run([sys.executable, str(extract), str(root / 'out' / rel / 'manifest.sha256.json'), str(target)], cwd=root, check=True)
    session = json.loads(target.read_text())['sessions'][0]
    v = session['views'][0]
    windows = v['sample_windows']
    if label == 'flip':
        regression = next(w for w in windows if (w['start_seq'], w['end_seq']) == (2, 3))
        assert regression['seconds'] == 5.257, regression
    if label == 'v1':
        assert len(v['excluded_comparison_windows']) == 1
        assert not any(w in v['comparable_sample_windows'] for w in v['excluded_comparison_windows'])
    strata = {}
    for w in v['comparable_sample_windows']:
        key = '/'.join(str(w['clocks'][k][0]) for k in ['clk_cpu_mhz', 'clk_gpu_mhz', 'clk_emc_mhz'])
        group = strata.setdefault(key, dict(windows=0, frames=0, seconds=0, cumulative_frame_ms=0))
        group['windows'] += 1
        group['frames'] += w['frames']
        group['seconds'] += w['seconds']
        group['cumulative_frame_ms'] += w['frames'] * w['mean_frame_ms']
    for g in strata.values():
        g['sampled_wall_fps'] = g['frames'] / g['seconds']
        g['weighted_profile_frame_ms'] = g.pop('cumulative_frame_ms') / g['frames']
    results[label] = dict(build=session['build'], run=session['run'], analysis=str(target), windows=len(windows), frames=v['frames'], seconds=sum(w['seconds'] for w in windows), comparable_clock_strata=strata, excluded_comparison_windows=v['excluded_comparison_windows'], labels_deferred=v['labels_deferred'], wait_max_ns=v['wait_max_ns'], submit_windows=len(session['submit_windows']) if session['submit_windows'] is not None else None, pm4_logged_error_matches=session['pm4_error_match_count'])
assert before == {str(p): sha(p) for p in originals}, 'Original outputs changed'
summary = dict(task='T2623', extractor_sha256=sha(extract), originals_preserved=before, regression_flip_seq2_3_seconds=5.257, results=results, limits=json.loads((out / 'flip-analysis.json').read_text())['limits'] + ['Clock strata are descriptive only: view/camera equivalence is not accredited; no accepted physical speedup or overlap proof.', 'Clock-change V1 interval retained in all-window data but excluded from comparable metrics. Earlier T2621 durations and tick placement are superseded.'])
(out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(results, indent=2))
print('PASS header tick regression, V1 clock exclusion, original output hashes unchanged')
