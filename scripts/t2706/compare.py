"""Prepare #834 OFF comparison. No console access; candidate requires verified receipt."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import statistics


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def session(receipt_path, extractor):
    r = load(receipt_path)
    assert r['transfer_verified']
    verified = {}
    for f in r['files']:
        p = Path(f['local'])
        assert f['verified'] and f['complete']
        assert p.stat().st_size == f['bytes'] and sha(p) == f['sha256']
        verified[p.name] = p
    p = verified['t8-telemetry.log']
    assert 'overlay.log' in verified
    s = extractor.analyze(dict(run_dir=str(p.parent), diagnostic='off'))
    assert tuple(s['identity']) == (r['build'], r['run'])
    rows = {}
    for line in p.read_text(errors='replace').splitlines():
        if 'SAMPLER seq=' in line:
            f = dict(re.findall(r'(\w+)=([^ ]+)', line))
            rows[int(f['seq'])] = f
    for w in s['windows']:
        for i in w['intervals']:
            a, b = rows[i['seq'] - 1], rows[i['seq']]
            i['wall_ms'] = (int(b['F_ns']) - int(a['F_ns'])) / 1e6
            assert i['wall_ms'] >= 0
        w['wall_ms_frame'] = cost([w], 'wall')
    s['metrics']['wall'] = metric(s, 'wall')
    s['receipt'] = dict(path=str(receipt_path), sha256=sha(receipt_path), files_verified=len(verified), nro_sha256=r['nro_sha256'])
    return s


def cost(windows, metric):
    intervals = [i for w in windows for i in w['intervals']]
    frames = sum(i['frames'] for i in intervals)
    return sum(i[metric + '_ms'] for i in intervals) / frames if frames else None


def metric(s, key):
    values = [cost([w], key) for w in s['windows']]
    valid = all(v is not None for v in values)
    return dict(weighted_ms_frame=cost(s['windows'], key), range_ms_frame=max(values)-min(values) if valid else None,
                sd_ms_frame=statistics.stdev(values) if valid else None, windows_ms_frame=values,
                leave_one_window_out_ms_frame=[cost([w for w in s['windows'] if w['index'] != omit], key) for omit in (1, 2, 3)])


def compare(base, candidate):
    result = {}
    geometry = all(w['start_tick']-s['anchor']['tick_ms'] == 35000+20000*j and
                   w['end_tick']-s['anchor']['tick_ms'] == 55000+20000*j
                   for s in (base, candidate) for j, w in enumerate(s['windows']))
    for key in ('cp', 'main', 'wall'):
        a, b = metric(base, key), metric(candidate, key)
        delta = a['weighted_ms_frame']-b['weighted_ms_frame'] if a['weighted_ms_frame'] is not None and b['weighted_ms_frame'] is not None else None
        noise = max(a['range_ms_frame'] or 0, b['range_ms_frame'] or 0)
        exclusions = []
        # Independent omissions include base-only, candidate-only and every pair.
        for x in (None, 1, 2, 3):
            for y in (None, 1, 2, 3):
                if x is None and y is None:
                    continue
                av = cost([w for w in base['windows'] if w['index'] != x], key)
                bv = cost([w for w in candidate['windows'] if w['index'] != y], key)
                exclusions.append(dict(omit_control=x, omit_candidate=y, reduction_ms_frame=av-bv if av is not None and bv is not None else None))
        eligible = base['eligible'] and candidate['eligible'] and geometry
        result[key] = dict(control=a, candidate=b, reduction_ms_frame=delta,
                           reduction_percent=100*delta/a['weighted_ms_frame'] if delta is not None and a['weighted_ms_frame'] else None,
                           internal_range_bound=noise, exclusions=exclusions, common_fixed_geometry=geometry,
                           above_internal_variation=bool(eligible and delta is not None and delta > noise and all(e['reduction_ms_frame'] is not None and e['reduction_ms_frame'] > 0 for e in exclusions if e['omit_control'] == e['omit_candidate'])),
                           all_independent_omissions_positive=all(e['reduction_ms_frame'] is not None and e['reduction_ms_frame'] > 0 for e in exclusions))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--candidate-receipt', type=Path)
    p.add_argument('--candidate-build', help='Expected T2698 build identity, mandatory with candidate')
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    root = args.root
    reference = load(root/'out/t2703/receipt.json')
    extractor_path = root/'out/t2703/extractor-t2695.py'
    assert sha(extractor_path) == reference['extractor']['sha256']
    spec = importlib.util.spec_from_file_location('extractor', extractor_path)
    extractor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(extractor)
    control_receipt = root/'out/t2701/receipt.json'
    assert sha(control_receipt) == reference['inputs']['off']['sha256']
    control = session(control_receipt, extractor)
    assert control['eligible'], control['reasons']
    baseline = load(root/'out/t2703/comparison.json')
    for key, refkey in [('cp', 'cp'), ('main', 'main'), ('wall', 'wall_ms_frame')]:
        assert abs(cost(control['windows'], key)-baseline[refkey]['off']) < 1e-9
    self_check = compare(control, control)
    assert all(v['reduction_ms_frame'] == 0 and not v['above_internal_variation'] for v in self_check.values())
    result = dict(task='T2706', rule=834, status='prepared_pending_P26', control=control,
                  validation=dict(t2703_reproduced=True, t2703_comparison_sha256=sha(root/'out/t2703/comparison.json'),
                                  extractor_sha256=sha(extractor_path), self_comparison=self_check),
                  limits=['Numerical acceptance requires eligible OFF runs, fixed marker-relative windows, delta above maximum internal range and positive delta omitting each corresponding window as in the existing comparator; all 15 independent omissions also reported as sensitivity, without changing acceptance.',
                          'Full intervals only; no interpolation or cost-based selection. Boundary continuity, cadence <=7s, coverage >=6s and cadence CV<=10% enforced by unchanged T2695 extractor.',
                          'Same save, camera, view, Original1920x1080 and functional correctness require P26 operator evidence; clocks at endpoints do not prove continuous residency. Actual target dimensions are not proven by these logs.',
                          'Adjacent windows are correlated; one run per build cannot establish exclusive causality. F_ns is elapsed present-endpoint wall time, not rendered FPS.'])
    if args.candidate_receipt:
        assert args.candidate_build, '--candidate-build required'
        candidate = session(args.candidate_receipt, extractor)
        assert candidate['identity'][0] == args.candidate_build
        assert candidate['identity'] != control['identity'], 'Candidate must be a distinct run'
        result.update(status='candidate_analyzed_functional_and_protocol_review_required', candidate=candidate, comparison=compare(control, candidate))
    target = args.output or root/'out/t2706/comparison.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2)+'\n')
    print(target)
    for key in ('cp', 'main', 'wall'):
        print(key, json.dumps(metric(control, key)))
    print('T2703 reproduction and self-comparison PASS; candidate', result['status'])


if __name__ == '__main__':
    main()
