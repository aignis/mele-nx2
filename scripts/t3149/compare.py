"""Prepare: python scripts/t3149/compare.py OUTPUT.json
Read candidate: python scripts/t3149/compare.py OUTPUT.json --candidate RUN_DIR
Add --same-scene-confirmed only with verified same save, camera and clocks.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path('/mnt/v/masseffect/me1-sw2')
CONTROL = ROOT / 'out/t3097/collection-resumed/control/6d00ead4a844989a73ea90b9cd00a6d9/cb8c156a33e2eb7a11d9eb2a9db40f32'
CONTROL_SHA = '4a91280bc42fac29485648fcd4f2254e67a8c6d6011bba2e45cc4f9ca2647895'
CONTROL_NRO = 'ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
CANDIDATE_SHA = 'db461d742327c1176b8264eb5e7f322ff66e85ca63bba8ee981c0209ca815412'
p = Path(__file__).parents[1] / 't2677/extract.py'
spec = importlib.util.spec_from_file_location('windows834', p)
w834 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w834)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(run):
    result = w834.analyze(dict(run_dir=str(run), diagnostic='off'))
    for w in result['windows']:
        w['wall_ms_frame'] = 1000*w['seconds']/w['frames'] if w['frames'] else None
    return result


def geometry(t):
    anchor = t['anchor']['tick_ms']
    return [(w['start_tick']-anchor, w['end_tick']-anchor,
             [i['seconds'] for i in w['intervals']],
             [(b['start_tick']-anchor, b['end_tick']-anchor) for b in w['boundary_discarded']])
            for w in t['windows']]


def compare(control, candidate, same_scene):
    reasons = [label+': '+reason for label, t in [('control', control), ('candidate', candidate)] for reason in t['reasons']]
    if geometry(control) != geometry(candidate):
        reasons.append('different window geometry (#834; no interpolation)')
    if not same_scene:
        reasons.append('same save/camera and candidate-to-run identity require physical collection confirmation')
    eligible = not reasons
    return dict(eligible=eligible, reasons=reasons,
                cpu=w834.compare(dict(v1=control, t2592=candidate))['t2592'],
                target_ms_frame=85,
                target_met=eligible and all(w['wall_ms_frame'] is not None and w['wall_ms_frame'] <= 85 for w in candidate['windows']),
                wall=[dict(index=a['index'], control=a['wall_ms_frame'], candidate=b['wall_ms_frame'], delta=b['wall_ms_frame']-a['wall_ms_frame'] if a['wall_ms_frame'] is not None and b['wall_ms_frame'] is not None else None) for a,b in zip(control['windows'],candidate['windows'])])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--candidate', type=Path)
    parser.add_argument('--same-scene-confirmed', action='store_true', help='E4 verified candidate identity; same save, camera and clocks')
    args = parser.parse_args()
    assert digest(CONTROL/'t8-telemetry.log') == CONTROL_SHA
    assert digest(ROOT/'out/t3143/T3143-overlap.nro') == CANDIDATE_SHA
    control = read(CONTROL)
    result = dict(task='T3149', control_nro_sha256=CONTROL_NRO,
                  candidate_nro_sha256=CANDIDATE_SHA, control_run=str(CONTROL),
                  control=control, status='prepared; physical candidate pending',
                  limits='OFF; #834 windows 35-55/55-75/75-95 s, complete intervals, boundary continuity, cadence <=7 s, coverage >=6 s. Wall, main and CP kept separate. No wait trace or GPU time inferred. Same save/camera and binary identity require collection confirmation.')
    if args.candidate:
        result['candidate_run'] = str(args.candidate)
        result['candidate'] = read(args.candidate)
        result['comparison'] = compare(control, result['candidate'], args.same_scene_confirmed)
        result['status'] = 'physical read; inspect eligibility and target_met separately'
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(result['status'], str(args.output))
    return 0 if control['eligible'] and ('comparison' not in result or result['comparison']['eligible']) else 2


if __name__ == '__main__':
    raise SystemExit(main())
