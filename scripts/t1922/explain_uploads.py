"""Extend T1918 late windows using existing logs and frozen compile receipts only."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import bisect


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    root = args.root
    previous = root/'out/t1918/correlation.json'
    data = json.loads(previous.read_text())
    assert sha(previous.read_bytes()) == '43345a0ac064bff822351301afc8ce68cda753499e2a9fce4dbd4d539c482b9a'
    sources = {}
    specs = {
        'texture_cache.cpp': [(751,818),(825,853),(879,949)],
        'buffer_cache.cpp': [(522,582),(831,842),(901,920)],
        'buffer_cache.h': [(133,139)],
        'tile_manager.cpp': [(205,214),(229,242),(280,286)],
        'image.cpp': [(410,415),(440,453)],
        'vk_rasterizer.cpp': [(221,250),(284,315),(384,394),(426,438)],
        't8_dirty_scanner.h': [(159,179),(236,247)],
        't8_frame_profile.h': [(78,94)],
        't351_host_import.h': [(71,87)],
        'vk_scheduler.cpp': [(440,451)],
        't400_metrics.h': [(8,19)],
    }
    receipt_base = root/'out/night-20261201/renderer-lab/baseline/compile-receipts'
    # Keep one effective source per name: duplicate paths hold identical headers.
    receipts = ['backend.cpp.o.json'] + ['src__video_core__'+n+'.o.json' for n in [
        'texture_cache__texture_cache.cpp', 'buffer_cache__buffer_cache.cpp',
        'texture_cache__tile_manager.cpp', 'texture_cache__image.cpp',
        'renderer_vulkan__vk_rasterizer.cpp', 'renderer_vulkan__vk_scheduler.cpp']]
    for name in receipts:
        receipt = json.loads((receipt_base/name).read_text())
        for item in receipt['sources']+receipt['headers']:
            path = item.get('git_path','')
            short = Path(path).name
            if short not in specs or short in sources:
                continue
            raw = subprocess.check_output(['git','show',item['commit']+':'+path], stderr=subprocess.DEVNULL)
            assert sha(raw) == item['sha256_after'], path
            lines = raw.decode().splitlines()
            sources[short] = {'git_path':path,'commit':item['commit'],'sha256':sha(raw),
                'receipt':str((receipt_base/name).relative_to(root)),
                'excerpts':[{'lines':[a,b],'text':'\n'.join(lines[a-1:b])} for a,b in specs[short]]}
    assert set(sources) == set(specs), set(specs)-set(sources)
    diag_path = 'scripts/t1749/frozen/38f031b8fae1cfa1/t196_buffer_diag.cpp'
    diag_raw = subprocess.check_output(['git','show','07f4127b76ecb24501cd6645f235a8a0e925c355:'+diag_path],stderr=subprocess.DEVNULL)
    sources['t196_buffer_diag.cpp'] = {'git_path':diag_path,'commit':'07f4127b76ecb24501cd6645f235a8a0e925c355',
        'sha256':sha(diag_raw),'receipt':None,'coverage':'Supplemental frozen source matching log keys; inherited object-to-source linkage not re-established.',
        'excerpts':[{'lines':[180,220],'text':'\n'.join(diag_raw.decode().splitlines()[179:220])}]}
    result = {'task':'T1922','input_sha256':sha(previous.read_bytes()),
        'scope':'Only T1918 late windows: M01 seq33-48, I02 seq39-57. No new phase or camera alignment. Stationary scene is not attested by these counters.',
        'source_scope':'Frozen Switch branch and headers checked against T1749 baseline compile receipts, renderer133 equivalence inherited from supplied recipe. Complete baseline-to-run inherited object linkage not re-established here.',
        'sources':sources,'late_windows':{},'phase_evidence':{}}
    for tag in ['M01','I02']:
        folder = root/'out/night-20261201/physical-today'/tag
        manifest = json.loads((folder/'manifest.sha256.json').read_text())
        for item in manifest['files']:
            raw = (root/item['local']).read_bytes()
            assert len(raw) == item['bytes'] and sha(raw) == item['sha256']
        rows = [w for w in data['runs'][tag]['six_interval_windows']
                if w['seq'][0] >= (33 if tag=='M01' else 39)]
        def fields(line):
            return dict(re.findall(r'(\w+)=([^\s]+)',line))
        buffer_rows = next(folder.rglob('t8-buffer.log')).read_text().splitlines()
        memory_samples = []
        current = None
        for i,line in enumerate(buffer_rows,1):
            f = fields(line)
            if f.get('event') == 'memory_sample':
                current = {'tick_ms':int(f['tick_ms']),'line':i,
                           't351_flush_bytes':int(f['t351_flush_bytes']),
                           't351_flushes':int(f['t351_flushes'])}
            elif f.get('event') == 't407_counts' and current is not None:
                for k in ['imported_bytes','imported_hit','stream_bytes','stream_hit','staging_bytes','staging_hit']:
                    current[k] = int(f[k])
                current['t407_line'] = i
                memory_samples.append(current)
                current = None
        times = [s['tick_ms'] for s in memory_samples]
        assert times == sorted(times)
        for k in ['imported_bytes','staging_bytes','t351_flush_bytes']:
            assert all(a[k]<=b[k] for a,b in zip(memory_samples,memory_samples[1:]))
        result['late_windows'][tag] = []
        for w in rows:
            keys = ['seq','tick_ms','relative_s','elapsed_s','frames','img_upload_bytes',
                    'bytes_hashed','stencil_refreshes','rt_reuploads','cpu_main_ms','cpu_cp_ms']
            row = {k:w[k] for k in keys}
            for name in ['R_ns','scan_ns','cp_pm4_ns','cp_upload_ns','cp_detile_ns',
                         'cp_stencil_ns','cp_t351_flush_ns','cp_submit_ns','gpu_ns']:
                row[name.replace('_ns','_ms')] = w[name]/1e6
            row['image_logical_MiB'] = w['img_upload_bytes']/2**20
            row['logical_bytes_divided_by_upload_wall_GB_s_NOT_bandwidth'] = w['img_upload_bytes']/w['cp_upload_ns'] if w['cp_upload_ns'] else None
            row['warning'] = 'Inclusive wall scopes, asynchronous GPU totals and kernel CPU ticks are different quantities; do not sum or subtract to infer missing exclusive work.'
            before_a = bisect.bisect_right(times,w['tick_ms'][0])-1
            after_a = bisect.bisect_left(times,w['tick_ms'][0])
            before_b = bisect.bisect_right(times,w['tick_ms'][1])-1
            after_b = bisect.bisect_left(times,w['tick_ms'][1])
            boundaries = [memory_samples[x] if 0<=x<len(times) else None for x in [before_a,after_a,before_b,after_b]]
            row['T196_boundary_records'] = boundaries
            row['T196_deltas_bounds'] = {k:[max(0,boundaries[2][k]-boundaries[1][k]) if boundaries[2] and boundaries[1] else None,
                                            boundaries[3][k]-boundaries[0][k] if boundaries[3] and boundaries[0] else None] for k in
                                           ['imported_hit','imported_bytes','staging_hit','staging_bytes','stream_hit','stream_bytes','t351_flush_bytes','t351_flushes']}
            row['T196_alignment_limit'] = 'Bounds from bracketing memory_sample.tick_ms. Following t407 counters are read later with no timestamp and non-atomic multi-field snapshot; bounds conditional on that skew. imported counts include all buffer bindings, not only images.'
            result['late_windows'][tag].append(row)
        terminal = next(folder.rglob('terminal.log'))
        terminal_lines = terminal.read_text().splitlines()
        # first SAMPLER tick obtained independently from the log (avoid assuming offsets).
        telemetry = next(folder.rglob('t8-telemetry.log'))
        first_tick = int(re.search(r' tick=(\d+) SAMPLER',telemetry.read_text())[1])
        opens = []
        events = set()
        for i,line in enumerate(terminal_lines,1):
            match = re.search(r' event=(\S+)',line)
            if match:
                events.add(match[1])
            if 'event=savedata_open_leave ' in line and 'John00_01.ps4sav' in line:
                ns = int(re.search(r' ns=(\d+)',line)[1])
                opens.append({'line':i,'relative_s':ns/1e9-first_tick/1000,'record':line})
        upstream = next(folder.rglob('t8-upstream.log'))
        import_rows = [{'line':i,'record':line} for i,line in enumerate(upstream.read_text().splitlines(),1)
                       if 'T351_HOST_IMPORT success=1' in line]
        phase = {'terminal_events':sorted(events),'saved_game_open_records':opens,
                 'host_import_success':import_rows,
                 't272_stages':next(folder.rglob('t272-stages.log')).read_text(),
                 'session_partial':next(folder.rglob('session.partial')).read_text(),
                 'phase':'unknown','camera':'unknown','can_exclude_loading_or_menu':False,
                 'reason':'Opening a saved game does not prove loading completion or first controllable gameplay frame. guest_main_enter means emulator guest entry, not gameplay. T272 only marks diagnostic begin; CACHE_PREP is pipeline preparation. Bink inactive is not gameplay certification.'}
        assert import_rows
        # T400 counters are emitted under T196 event names, not a T400 prefix.
        t400_rows = []
        for item in manifest['files']:
            p = root/item['local']
            if p.suffix in ['.log','.partial']:
                for i,line in enumerate(p.read_text(errors='replace').splitlines(),1):
                    if re.search(r'\bT400\b|\b(staging_bytes|imported_bytes|stream_bytes)=',line):
                        t400_rows.append({'file':p.name,'line':i,'record':line[:1000]})
        phase['existing_source_path_counter_row_count'] = len(t400_rows)
        phase['existing_source_path_counter_examples'] = t400_rows[:2]+t400_rows[-2:]
        phase['T407_staging_bytes_observed_values'] = sorted(set(s['staging_bytes'] for s in memory_samples))
        phase['T407_stream_bytes_observed_values'] = sorted(set(s['stream_bytes'] for s in memory_samples))
        result['phase_evidence'][tag] = phase
    result['explanation'] = [
        'img_upload_bytes is not host memcpy bytes. Normal RefreshImage adds the sum of selected mip_size before ObtainBufferForImage, DetileImage and Image::Upload; stencil adds proxy guest_size immediately before copyBufferToImage.',
        'Both producers lead to a buffer-to-image copy command on successful completion of the path. Bytes are nominal guest/mip sizes, not necessarily exact copy extents or physical bus traffic; an exception before enqueue and later GPU completion are not distinguished by the counter.',
        'Stencil is outside cp_upload_ns. Its source selection, detile and copy enqueue are inside cp_stencil_ns; its detile subcall also contributes to cp_detile_ns. Normal detile is inside cp_upload_ns and cp_detile_ns. Hence detile can exceed upload across all calls; this is not impossible or a separate additive cost.',
        'The very small cp_upload_ns in later intervals measures host wall time of command preparation (with CP-role gating), not GPU execution. GPU detile dispatch and buffer-to-image transfers run asynchronously. Divide logical bytes by cp_upload_ns only to demonstrate denominator mismatch, never as bandwidth.',
        'ME1_HOST_IMPORT_BUFFERS=1 in baseline buffer/scheduler receipt commands, and both runs log successful T351 host import. GPU-written aligned ranges without CPU modifications can return the imported source buffer directly; other aligned imported ranges queue cache maintenance and return a buffer without CPU staging memcpy.',
        'Normal RefreshImage calls ObtainBufferForImage with the default gpu_written=false, so its imported aligned source queues a flush and returns through ObtainBuffer/SynchronizeBuffer without a staging memcpy. Only stencil passes an explicit GPU-written hint derived from CPU-dirty flags; tracker checks still apply. The generic direct-GPU-hit shortcut must not be attributed to every normal refresh.',
        'Unaligned imported ranges may wait/invalidate then CopySparseMemory into staging. Non-imported ranges may reuse a resident buffer, synchronize dirty subranges, or stage CPU data. T196/t407 rows are present: imported requests grow while observed staging/stream bytes remain0. This supports imported-buffer use and no activity in those counted fallback paths, but imported_bytes includes generic buffer bindings and writable requests, not only image refreshes; no physical share of image bytes is identified.',
        'Reusing a source buffer or skipping detile for linear layout does not skip the final image copy. Reuse of an already clean image returns before either byte increment. rt_reuploads excludes initial content, GPU-dirty aliases and the separate stencil producer, so zero does not establish zero refresh traffic.',
        'Not every late interval has small upload time: I02 seq39-45 has2709.729408ms upload and2718.274432ms detile; later I02 seq45-51 and51-57 have12.898112ms and10.768608ms upload. Do not mix that transition with the later small-scope observations.',
        'T196 memory_sample.t351_flush_bytes sums aligned merged flush ranges per batch, which can revisit the same memory across submissions and cover generic buffers. These are requested cache-maintenance range bytes, not measured physical bytes flushed or image-copy bytes. T407 imported_bytes likewise counts repeated requested ranges, not unique memory or completed copies.'
    ]
    result['cost_accounting'] = {
        'scanner':'scan_ns is inclusive Scan wall time, including page iteration, hashes and invalidation callbacks. It can sit within buffer synchronization/RefreshImage and therefore within PM4 and sometimes upload. Published at presents, so boundary skew applies. bytes_hashed is repeated page-hash work, independent of image copy bytes.',
        'pm4':'cp_pm4_ns surrounds renderer Draw/DrawIndirect/DispatchDirect/DispatchIndirect, includes failed/early-return paths, resource binding, scanner and nested refresh work; excludes command processor work outside those entrypoints. Wall ns may include scheduling/blocking.',
        'normal_upload':'cp_upload_ns starts only after dirty/mip-hash checks and selection; covers source obtain, queue-flush calls, detile host call and image command recording. Excludes stencil producer, earlier scanner/mip hashes, later GPU execution and submit-time FlushPending.',
        'stencil':'cp_stencil_ns wraps stencil producer; cp_detile_ns measures its nested detile call too. Neither is exclusive GPU execution time.',
        'flush':'cp_t351_flush_ns includes QueueFlush bookkeeping and submit-time FlushPending merge plus vkFlushMappedMemoryRanges call, CP-role gated. It is not exclusively driver cache-flush time, is not exclusive of caller scopes and is not image-specific. Direct Sync invalidation has no dedicated split.',
        'submit':'cp_submit_ns measures graphics queue submit API call, not GPU completion; pending flush occurs before that scope.',
        'total_cp':'cpu_cp_ms is kernel execution tick delta at sampler; R_ns accumulates kernel execution at presents. They include other CP work and have different endpoints from wall scopes; subtraction does not isolate a residual.',
        'total_gpu':'gpu_ns counts asynchronous completed submission timestamp intervals. No per-image-copy/detile/pass attribution; cannot partition it between draws, transfers, compute or synchronization.',
        'not_identified':['Exact exclusive scanner/PM4/upload CPU split','image byte split between normal/stencil and source paths','CPU memcpy bytes','GPU copy region bytes and completion by path','GPU detile and transfer duration','physical cache-maintenance/bus bytes','time in unscoped CP paths and exclusive waiting','loading/menu/gameplay and camera']}
    result['minimum_missing_counter'] = {
        'answer':'A single scalar cannot distinguish reuse of a source (which still feeds a GPU copy) from image reuse (which emits none). Minimum is one cumulative path-classified event family with count and byte deltas, sharing the SAMPLER epoch.',
        'existing_logical_counter':'Keep img_upload_bytes but split producer=normal|stencil.',
        'missing_axes':['source_outcome=imported_GPU_alias|imported_CPU_visible|resident_buffer|CPU_staging and actual cpu_copy_bytes at CopySparseMemory/UploadCopies',
                        'image_outcome=clean_reuse|hash_skip|copy_enqueued with exact copy-region bytes at the final buffer-to-image emission; count zero-byte reuse events'],
        'completion_limit':'copy_enqueued is a real recorded operation, not proof it executed. To claim completed copies, associate the same byte/event totals with submission tick and retire after GPU completion. None of these counts would measure physical bus bytes or GPU duration.',
        'existing_partial_counters':'T400 imported_hit/imported_bytes/staging_hit/staging_bytes are emitted as T196 event=t407_counts, bracketed here by memory_sample.tick_ms. They classify requested buffer source ranges globally, omit some resident-buffer/copy outcomes and do not supply image-specific source byte splits, exact final GPU-copy bytes or clean-image reuse counts. staging/stream zero applies only to these covered counters, not every possible memcpy in the renderer.',
        'implementation':'Proposal only: no instrumentation added.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('PASS:32 run hashes,11 receipt-verified sources+1 supplemental Git source;6 late windows;phase unknown;T400 rows='+str(sum(p['existing_source_path_counter_row_count'] for p in result['phase_evidence'].values())))
    for tag,rows in result['late_windows'].items():
        for row in rows:
            print(tag,row['seq'],'MiB',round(row['image_logical_MiB'],3),'upload_ms',row['cp_upload_ms'],
                  'scanner_ms',row['scan_ms'],'PM4_ms',row['cp_pm4_ms'])


if __name__ == '__main__':
    main()
