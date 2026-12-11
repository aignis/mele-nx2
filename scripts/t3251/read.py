"""Read verified OFF originals with the unmodified T2677 window reader."""
import argparse, hashlib, importlib.util, json, re
from pathlib import Path
ROOT = Path('V:/masseffect/me1-sw2') if Path('V:/').exists() else Path('/mnt/v/masseffect/me1-sw2')
def path(value):
    s = str(value).replace('\\', '/')
    if s.lower().startswith('v:/masseffect/me1-sw2/'):
        return ROOT / s[len('V:/masseffect/me1-sw2/'):]
    return ROOT / s
spec = importlib.util.spec_from_file_location('off_reader', Path(__file__).parents[1] / 't2677/extract.py')
reader = importlib.util.module_from_spec(spec); spec.loader.exec_module(reader)
def read(receipt):
    r = json.loads(path(receipt).read_text(encoding='utf-8-sig'))
    manifest = json.loads(path(r['manifest']).read_text(encoding='utf-8-sig'))
    checked = []
    for item in manifest['files']:
        f = path(item['local']); data = f.read_bytes()
        assert len(data) == item['bytes'] and hashlib.sha256(data).hexdigest() == item['sha256'], f
        checked.append(str(f))
    p = path(r['local_run'])
    result = reader.analyze(dict(run_dir=str(p), diagnostic='off'))
    assert result['identity'] == [r['build'], r['run']] or tuple(result['identity']) == (r['build'], r['run'])
    result['receipt'] = r; result['verified_files'] = len(checked)
    logs = '\n'.join(f.read_text(errors='replace') for f in p.glob('*.log'))
    result['run_end_present'] = 'RUN_END' in logs
    for w in result['windows']:
        w['wall_ms_frame'] = 1000*w['seconds']/w['frames'] if w['frames'] else None
    # Preserve rejected observations for diagnosis without changing reader gates.
    rows = {}
    for line in (p/'t8-telemetry.log').read_text(errors='replace').splitlines():
        if 'SAMPLER seq=' not in line: continue
        fields = dict(re.findall(r'(\w+)=([^ ]+)', line))
        fields['sample_tick'] = int(re.search(r' tick=(\d+) SAMPLER', line).group(1))
        rows[int(fields['seq'])] = fields
    rows = sorted(rows.values(), key=lambda r:r['sample_tick'])
    result['error_history'] = [dict(seq=int(r['seq']),tick=r['sample_tick'],errno=int(r.get('errno',0)),before_mark=r['sample_tick'] < result['anchor']['tick_ms']) for r in rows if int(r.get('errno',0)) != 0]
    result['rejected_observations_only'] = []
    for w in result['windows']:
        pairs = [(a,b) for a,b in zip(rows,rows[1:]) if w['start_tick'] <= a['sample_tick'] < b['sample_tick'] <= w['end_tick']]
        frames = sum(int(b['frames'])-int(a['frames']) for a,b in pairs)
        seconds = sum((b['sample_tick']-a['sample_tick'])/1000 for a,b in pairs)
        result['rejected_observations_only'].append(dict(index=w['index'],frames=frames,seconds=seconds,wall_ms_frame=1000*seconds/frames if frames else None,main_ms_frame=sum(int(b['cpu_main_ms']) for a,b in pairs)/frames if frames else None,cp_ms_frame=sum(int(b['cpu_cp_ms']) for a,b in pairs)/frames if frames else None,rows=[{k:r.get(k) for k in ('seq','sample_tick','errno','snapshot_busy','snapshot_error','final','clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz')} for a,b in pairs for r in (a,b)]))
    n = sum(w['frames'] for w in result['windows'])
    result['wall_ms_frame'] = 1000*sum(w['seconds'] for w in result['windows'])/n if n else None
    return result
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--f4', default='out/t3247/originals-for-E2.json'); p.add_argument('--t3143'); p.add_argument('--output', default='out/t3271/reread.json'); a = p.parse_args()
    sessions = dict(f4=read(a.f4)); result = dict(sessions=sessions, limits=['SAMPLER frame counter cadence; not verified rendered FPS.', 'Scene and camera equivalence require separate evidence; telemetry eligibility alone is insufficient.'])
    if a.t3143:
        sessions['t3143'] = read(a.t3143)
        result['cpu_comparison'] = reader.compare(dict(v1=sessions['f4'], t2592=sessions['t3143']))
        result['wall_comparison'] = [dict(window=f'{35+20*i}-{55+20*i}s', f4_ms=b['wall_ms_frame'], t3143_ms=c['wall_ms_frame'], difference_ms=c['wall_ms_frame']-b['wall_ms_frame'] if None not in (c['wall_ms_frame'], b['wall_ms_frame']) else None) for i,(b,c) in enumerate(zip(sessions['f4']['windows'], sessions['t3143']['windows']))]
        result['descriptive_comparison_only'] = [dict(window=f'{35+20*i}-{55+20*i}s', f4_ms=b['wall_ms_frame'],t3143_ms=c['wall_ms_frame'],difference_ms=c['wall_ms_frame']-b['wall_ms_frame'] if None not in (b['wall_ms_frame'],c['wall_ms_frame']) else None,comparable=False) for i,(b,c) in enumerate(zip(sessions['f4']['rejected_observations_only'],sessions['t3143']['rejected_observations_only']))]
        candidate = sessions['t3143']
        result['absolute_threshold'] = dict(threshold_ms=85,metric='SAMPLER elapsed milliseconds per frame counter increment',eligible=candidate['eligible'],weighted_ms=candidate['wall_ms_frame'],window_ms=[w['wall_ms_frame'] for w in candidate['windows']],passes=bool(candidate['eligible'] and candidate['wall_ms_frame'] is not None and candidate['wall_ms_frame']<=85 and all(w['wall_ms_frame'] is not None and w['wall_ms_frame']<=85 for w in candidate['windows'])),limits='Independent of paired comparison; scene/camera and rendered FPS are not established.')
        result['paired_comparison'] = dict(eligible=sessions['f4']['eligible'] and candidate['eligible'],improvement_accredited=False,reason='F4 has zero accepted seconds in every window: persistent errno preceding mark. Scene/camera equivalence also unestablished.')
        result['le85ms_accredited'] = result['absolute_threshold']['passes']
        result['team_findings'] = dict(tasks=['T3250','T3253'],source='Orchestrator instruction T3255',finding='F4: zero accepted seconds in all windows, persistent error before mark; preserve descriptive values and independent T3143 eligibility.')
    correction_spec=importlib.util.spec_from_file_location('publication_correction',Path(__file__).parents[1]/'t3271/correct.py');correction=importlib.util.module_from_spec(correction_spec);correction_spec.loader.exec_module(correction)
    result=correction.correct(result)
    dest=path(a.output);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(output=str(dest),unit=result['unit_correction']['unit'],guest_threshold=result['absolute_threshold']),indent=2))
