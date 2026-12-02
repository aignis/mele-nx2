"""Offline correlation of today's verified runs; standard library only.

python scripts/t1918/correlate.py --root V:/masseffect/me1-sw2 --output ...
No interpolation of draw ordinals, no scene identity inferred.
"""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import re


def source_evidence(root):
    base = root/'out/night-20261201/renderer-lab/baseline/compile-receipts'
    wanted = ['backend.cpp', 'vk_rasterizer.cpp', 'texture_cache.cpp',
              't633_resolution_measure.h', 't8_frame_profile.h']
    evidence = {}
    for receipt in ['backend.cpp.o.json', 'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o.json',
                    'src__video_core__texture_cache__texture_cache.cpp.o.json']:
        d = json.loads((base/receipt).read_text())
        for item in d['sources']+d['headers']:
            path = item.get('git_path','')
            if path and Path(path).name in wanted:
                # Use canonical repo files when present, otherwise frozen Git blobs.
                import subprocess
                raw = subprocess.check_output(['git','show',item['commit']+':'+path],stderr=subprocess.DEVNULL)
                sha = hashlib.sha256(raw).hexdigest()
                assert sha == item['sha256_after'], path
                evidence[path] = {'commit':item['commit'],'sha256':sha,
                                  'receipt':str((base/receipt).relative_to(root))}
    assert len(evidence) == 5
    return evidence


def fields(line):
    # First occurrence matters: T63 appends another tick= to SAMPLER rows.
    result = {}
    for k, v in re.findall(r"(\w+)=([^\s]+)", line):
        result.setdefault(k, v)
    return result


def analyze(root, tag):
    folder = root / 'out/night-20261201/physical-today' / tag
    manifest = json.loads((folder / 'manifest.sha256.json').read_text())
    verified = []
    for f in manifest['files']:
        p = root / f['local']
        raw = p.read_bytes()
        assert len(raw) == f['bytes'] and hashlib.sha256(raw).hexdigest() == f['sha256'], p
        verified.append({'path': f['local'], 'sha256': f['sha256'], 'bytes': len(raw)})
    assert len(verified) == 16
    log = next(folder.rglob('t8-telemetry.log'))
    samplers, draws = [], []
    for number, line in enumerate(log.read_text().splitlines(), 1):
        if ' SAMPLER ' in line:
            d = fields(line)
            d['line'] = number
            samplers.append(d)
        elif line.startswith('T633 sample=') and ' draw=' in line:
            d = fields(line)
            draws.append((int(d['timestamp_ns']), int(d['draw']), number))
    draws.sort()
    assert all(x[1] <= y[1] for x, y in zip(draws, draws[1:])), 'ordinal reset/thread change'
    assert all(int(x['seq'])+1 == int(y['seq']) for x, y in zip(samplers, samplers[1:]))
    times = [d[0] for d in draws]

    def boundary(t):
        # tick is integer ms taken before snapshot and CPU reads. These bounds
        # cover only logged timestamp quantization, not unlogged snapshot skew.
        lo = bisect.bisect_right(times, t - 1000000) - 1
        hi = bisect.bisect_left(times, t + 1000000)
        return (draws[lo] if lo >= 0 else None,
                draws[hi] if hi < len(draws) else None)

    cumulative = ['frames', 'F_ns', 'R_ns', 'scan_ns', 'drain_ns', 'finish_ns',
                  'bytes_hashed', 'img_upload_bytes', 'rt_reuploads', 'stencil_refreshes',
                  'submits', 'gpu_ns', 'gpu_ts_submits', 't450_gpu_dirty_marks',
                  'cp_pm4_ns', 'cp_t351_flush_ns', 'cp_upload_ns', 'cp_detile_ns',
                  'cp_stencil_ns', 'cp_submit_ns']

    def window(i, j):
        a, b = samplers[i], samplers[j]
        start, end = int(a['tick'])*1000000, int(b['tick'])*1000000
        w = {'seq': [int(a['seq']), int(b['seq'])], 'lines': [a['line'], b['line']],
             'tick_ms': [int(a['tick']), int(b['tick'])],
             'elapsed_s': (end-start)/1e9,
             'relative_s': [(start-int(samplers[0]['tick'])*1000000)/1e9,
                            (end-int(samplers[0]['tick'])*1000000)/1e9]}
        for k in cumulative:
            w[k] = int(b[k])-int(a[k])
            assert w[k] >= 0, (tag, k, w['seq'])
        for k in ['cpu_main_ms', 'cpu_cp_ms', 'cpu_pend_ms']:
            # Already interval deltas: sum; never difference them again.
            w[k] = sum(int(s[k]) for s in samplers[i+1:j+1])
        bounds_a, bounds_b = boundary(start), boundary(end)
        w['ordinal_boundary_evidence'] = [bounds_a, bounds_b]
        low = max(0, bounds_b[0][1]-bounds_a[1][1]) if bounds_b[0] and bounds_a[1] else None
        high = bounds_b[1][1]-bounds_a[0][1] if bounds_b[1] and bounds_a[0] else None
        w['draw_invocations_bounds'] = [low, high]
        w['frames_per_s'] = w['frames']/w['elapsed_s']
        w['present_interval_minus_sampler_ms'] = w['F_ns']/1e6-(end-start)/1e6
        w['cpu_main_zero_rows'] = [int(s['seq']) for s in samplers[i+1:j+1] if int(s['cpu_main_ms']) == 0]
        for out, k in [('frame_wall_ms_per_frame','F_ns'), ('cp_cpu_ms_per_frame','R_ns'),
                       ('scan_wall_ms_per_frame','scan_ns'), ('pm4_wall_ms_per_frame','cp_pm4_ns')]:
            w[out] = w[k]/1e6/w['frames'] if w['frames'] else None
        for k in ['cpu_main_ms','cpu_cp_ms','cpu_pend_ms']:
            w[k+'_per_frame'] = w[k]/w['frames'] if w['frames'] else None
        w['draw_invocations_per_s_bounds'] = [v/w['elapsed_s'] if v is not None else None for v in [low,high]]
        w['image_upload_MiB_per_s'] = w['img_upload_bytes']/2**20/w['elapsed_s']
        w['ms_per_draw_descriptive'] = {}
        for k, value in [('main_cpu',w['cpu_main_ms']), ('cp_cpu_sampler',w['cpu_cp_ms']),
                         ('cp_cpu_present',w['R_ns']/1e6), ('pm4_wall',w['cp_pm4_ns']/1e6)]:
            w['ms_per_draw_descriptive'][k] = [value/high if high and high>0 else None,
                                                    value/low if low and low>0 else None]
        for k in ['render_passes','active_textures','uploaded_texture_count','lights','shadows']:
            w[k] = None
        return w

    # Begin at seq3: seq1 has no PROFILE; seq2 contains first CPU baseline.
    fine = [window(i,i+1) for i in range(2,len(samplers)-1)]
    coarse = [window(i,min(i+6,len(samplers)-1)) for i in range(2,len(samplers)-1,6)]
    ordered = sorted(coarse,key=lambda w:w['frame_wall_ms_per_frame'])
    return {'verified_files':verified, 'sampler_count':len(samplers),
            'draw_sample_count':len(draws), 'draw_sample_range':[draws[0],draws[-1]],
            'sampler_intervals':fine,'six_interval_windows':coarse,
            'cheapest_window':ordered[0], 'most_expensive_window':ordered[-1],
            'all_after_baseline':window(2,len(samplers)-1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args = ap.parse_args()
    result = {'task':'T1918', 'runs':{t:analyze(args.root,t) for t in ['M01','I02']},
              'renderer_source_evidence':source_evidence(args.root),
              'source_scope':'Frozen renderer sources verified against T1749 baseline compile receipts, supplied as equivalent renderer133. This analysis does not independently prove complete baseline-to-M01/I02 inherited object linkage. Runtime CPU sampler meaning inspected in runtime/switch/source/lift_threads.c:1041 and lift_thread_cpu_fmt.h:21-45; source-to-binary linkage not re-established here.',
              'fixed_cost_estimate':None,
              'fixed_cost_reason':'No controlled draw variation, no same-scene/camera attestation, sparse ordinal boundaries; heterogeneous boot/loading/gameplay cannot identify fixed and variable CPU components.',
              'alignment':'Within each run only: identical SAMPLER endpoints for cumulative deltas and sum of already-delta CPU samples. Six consecutive intervals reduce sparse-draw uncertainty. Relative time is not scene alignment across runs. No interpolation.',
              'uncertainty':['Ordinal bounds assume a single monotonic CP collector (checked in observed samples). They bound draw invocations at logged tick boundaries, not fully synchronized CPU snapshots.',
                             'frames counts successful present snapshots. F_ns includes full inter-present durations assigned at snapshot publication; a long present gap can straddle SAMPLER boundaries. present_interval_minus_sampler_ms exposes that mismatch; F/frames is the mean of published intervals, not window elapsed/frames.',
                             'cpu_main_ms can be zero: no per-read validity flag distinguishes no execution, missing handle or failed read. Main is the native main handle, not sum of guest workers or necessarily the hottest gameplay thread. Zero rows are listed explicitly.',
                             'tick has 1ms resolution; boundary lookup expands +/-1ms. Snapshot and kernel thread reads occur later, without their own timestamp or validity result: unbounded read skew and retained CP values remain possible.',
                             'R_ns is CP kernel CPU ticks accumulated at successful presents, not renderer wall time. CPU sampler is sampled later independently; pending frame work can straddle endpoints.',
                             'ms/draw are descriptive ratios of all thread activity to draw invocations, including unrelated work; not causal marginal cost or GPU execution time.',
                             'No hardware/multi-indirect subdraw count; T633 ordinal increments once per Rasterizer::BeginRendering after FilterDraw/pipeline/resources checks in Draw/DrawIndirect.',
                             'Blackbox files empty: unavailable evidence, never zero draws. Pases/active textures/lights/shadows and total uploaded texture count unavailable.',
                             'rt_reuploads counts CPU refreshes of GPU-owned content while !is_gpu_dirty; zero does not exclude GPU-buffer alias uploads or other image refreshes.',
                             'img_upload_bytes is logical guest/image upload bytes, including GPU-buffer aliases, not proven physical bus traffic or unique texture bytes.',
                             'cp_*_ns are wall scopes on CP and may nest (upload/detile/PM4); do not sum them or subtract as disjoint CPU times.',
                             'game_ms is cumulative residual (F-R-drain-finish)/frames, not main thread CPU. cp_ms is cumulative R/frames; both must not be used as interval deltas.',
                             'submits are scheduler submissions, not passes or draws. gpu_ns measures asynchronous completed timestamp submissions, not same-window frame GPU cost.']}
    result['within_run_contrasts'] = []
    for tag, before, after in [('M01',[27,33],[33,39]),('I02',[33,39],[39,45])]:
        rows = result['runs'][tag]['six_interval_windows']
        pair = [next(w for w in rows if w['seq']==seq) for seq in [before,after]]
        keys = ['seq','elapsed_s','frames','draw_invocations_bounds','draw_invocations_per_s_bounds',
                'cpu_main_ms','cpu_main_zero_rows','cpu_cp_ms','img_upload_bytes',
                'image_upload_MiB_per_s','rt_reuploads','stencil_refreshes',
                'present_interval_minus_sampler_ms']
        result['within_run_contrasts'].append({'run':tag,'before':{k:pair[0][k] for k in keys},
            'after':{k:pair[1][k] for k in keys},
            'conclusion':'More draw invocations, image bytes, stencil refreshes and CP CPU coexist in the later interval. Not evidence of lights/shadows/passes or causal cost; phases and camera unknown.'})
    result['late_window_descriptive_cost'] = {}
    for tag, seq in [('M01',[39,45]),('I02',[51,57])]:
        w = next(w for w in result['runs'][tag]['six_interval_windows'] if w['seq']==seq)
        result['late_window_descriptive_cost'][tag] = w
    result['counter_semantics'] = {
        'frames':'Successful lift_vc_present snapshots, not guest simulation updates.',
        'F_ns':'Cumulative full inter-present elapsed ns; delta/frames gives mean published interval, boundaries may straddle sampler.',
        'R_ns':'Cumulative CP actual execution CPU ns read from kernel at present; excludes blocked time on Switch.',
        'cpu_main_ms':'Already-delta native main thread kernel ticks converted to integer ms. Sum rows a+1..b; not all guest workers.',
        'cpu_cp_ms':'Already-delta CP kernel CPU ms; retained previous delta possible on failed reads, no per-read validity in log.',
        'T633.draw':'CP thread_local ordinal incremented once on Rasterizer::BeginRendering in Draw/DrawIndirect after early rejection checks. Indirect multidraw expands on GPU; not counted here. Not a pass counter.',
        'T633.samples':'At most4 retained render states per5-second collection, deduplicated/reservoir; sort individual timestamp_ns, never batch time or row order. Not exhaustive active textures or passes.',
        'img_upload_bytes':'Cumulative logical image refresh bytes; initial uploads and GPU-buffer aliases included. No unique image count or physical transfer-byte guarantee.',
        'rt_reuploads':'Cumulative refresh events with gpu_owned && !is_gpu_dirty only. Zero does not exclude other reuploads.',
        'stencil_refreshes':'Cumulative invocation count of stencil refresh path; cannot identify shadow/light passes.',
        'scan_ns':'Cumulative scanner wall ns published at presents; delta/frames is wall ms per published frame.',
        'bytes_hashed':'Cumulative scanner bytes; repeated hashing counted repeatedly, not unique resident bytes.',
        'cp_pm4_ns':'Cumulative CP wall scopes around Draw/DrawIndirect/DispatchDirect/DispatchIndirect including inner work and early returns; not a draw timer alone.',
        'cp_upload_ns_cp_detile_ns':'Cumulative CP wall scopes with nesting, cannot add as disjoint costs.',
        'submits_gpu_ts_submits':'Scheduler submissions and completed GPU timestamp submissions respectively; neither is a pass/frame/draw denominator.',
        'ms_per_draw_descriptive':'[numerator/draw_upper,numerator/draw_lower]; null means missing bound or zero denominator. Draw-bound uncertainty only, not a statistical CI or full snapshot-skew bound.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    for tag,d in result['runs'].items():
        print(tag,'files',len(d['verified_files']),'samplers',d['sampler_count'],'draw samples',d['draw_sample_count'])
        for title in ['cheapest_window','most_expensive_window','all_after_baseline']:
            w=d[title]
            print(title,json.dumps({k:w[k] for k in ['seq','relative_s','frames','frame_wall_ms_per_frame','draw_invocations_bounds','cpu_main_ms','cpu_cp_ms','img_upload_bytes','rt_reuploads','stencil_refreshes','ms_per_draw_descriptive']}))


if __name__ == '__main__':
    main()
