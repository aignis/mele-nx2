"""P65 read-only reanalysis. Run from any cwd; originals are hash checked first."""
import hashlib, importlib.util, json, re, subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2'); W=Path(__file__).resolve().parents[2]; O=R/'out/t3690'; O.mkdir(exist_ok=True)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x): (O/n).write_text(json.dumps(x,indent=2)+'\n')
def mod(name,file):
 s=importlib.util.spec_from_file_location(name,W/'scripts'/file); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
trace_reader=mod('trace_reader','t3087/analyze.py');old=mod('old','t2677/extract.py');image=mod('image','t3279/read.py')
report={}
for label in ('control','async'):
 mp=R/'out/t3687'/label/'manifest.sha256.json'; m=json.loads(mp.read_text()); verified=[]
 for f in m['files']:
  p=R/f['local']; assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];verified.append(f['local'])
 d=next((mp.parent).glob('*/*/emergency.log')).parent
 marker=old.marker_anchor(d);anchor=marker['tick_ms'];events=[json.loads(l)for l in (d/'off-autobench.jsonl').read_text().splitlines()];assert events[0]['mark_ms']==anchor and events[-1]['event']=='DONE'
 session=(d/'session.partial').read_text();assert 'RUN_END build='+d.parent.name+' run='+d.name in session
 rows=trace_reader.trace(d/'present-waits.jsonl');n=len(rows); totals={k:sum(r[k]for r in rows.values())for k in trace_reader.KEYS}
 raw=old.analyze(dict(run_dir=str(d),diagnostic='off'));save(label+'-existing-reader.json',raw);save(label+'-image-reader.json',image.analyze(d))
 samples=[]
 for l in (d/'t8-telemetry.log').read_text().splitlines():
  if 'SAMPLER seq=' not in l:continue
  f=dict(re.findall(r'(\w+)=([^ ]+)',l));f['relative_ms']=int(re.search(r' tick=(\d+) SAMPLER',l)[1])-anchor;samples.append(f)
 def bridge(s):return s.get('present_bridge_valid')=='1' and s['present_before']==s['present_after'] and all(s.get(k,'0')=='0'for k in ('errno','snapshot_busy','snapshot_error','final')) and tuple(s.get('clk_'+x+'_mhz')for x in ('cpu','gpu','emc'))==('998','1007','3200')
 windows=[]
 for lo,hi in ((35000,55000),(55000,75000),(75000,95000)):
  accepted=[]; rejected=[]
  for a,b in zip(samples,samples[1:]):
   if not lo<=a['relative_ms']<b['relative_ms']<=hi:continue
   if not (bridge(a) and bridge(b) and int(b['seq'])==int(a['seq'])+1 and b['relative_ms']-a['relative_ms']<=7000):
    rejected.append([a['seq'],b['seq']]);continue
   first,last=int(a['present_after']),int(b['present_before']);assert 0<=first<last<=n
   rr=[rows[i]for i in range(first+1,last+1)];assert len(rr)==last-first
   accepted.append(dict(seq=[int(a['seq']),int(b['seq'])],relative_ms=[a['relative_ms'],b['relative_ms']],trace_ids=[first+1,last],publications=len(rr),wall_ms=b['relative_ms']-a['relative_ms'],main_ms=int(b['cpu_main_ms']),cp_ms=int(b['cpu_cp_ms']),totals_ns={k:sum(r[k]for r in rr)for k in trace_reader.KEYS}))
  nn=sum(a['publications']for a in accepted);wall=sum(a['wall_ms']for a in accepted)
  windows.append(dict(window_ms=[lo,hi],accepted_ms=wall,coverage_percent=wall/200,publications=nn,wall_ms_per_publication=wall/nn if nn else None,ticket_ms_per_publication=sum(a['totals_ns']['ticket_wait_ns']for a in accepted)/nn/1e6 if nn else None,intervals=accepted,rejected_bridge_intervals=rejected,paired_comparable=False,limit='Diagnostic trace-boundary subset; historical PROFILE reader remains rejected; no imputed boundaries.'))
 elapsed=events[-1]['elapsed_ms'];after=[s for s in samples if s['relative_ms']>=elapsed];before=[s for s in samples if 0<=s['relative_ms']<elapsed]
 report[label]=dict(build=d.parent.name,run=d.name,manifest_sha256=sha(mp),verified_files=len(verified),marker=marker,off_events=events,run_end=True,closed_trace_publications=n,trace_totals_ns=totals,trace_ms_per_publication={k:v/n/1e6 for k,v in totals.items()},losses=0,ticket_overflow=0,all_stage5_result0=True,ticket_id_range=[min(t['ticket']for r in rows.values()for t in r['tickets']),max(t['ticket']for r in rows.values()for t in r['tickets'])],nominal_elapsed_divided_closed_trace_count_ms=elapsed/n,nominal_rate_is_not_exact_100s_count=True,trace_endpoint_brackets=dict(last_pre_done={k:before[-1].get(k)for k in ('relative_ms','present_bridge_valid','present_before','present_after')},first_post_done={k:after[0].get(k)for k in ('relative_ms','present_bridge_valid','present_before','present_after')}),profile_valid_values=sorted(set(s['valid']for s in samples)),profile_frames_values=sorted(set(s['frames']for s in samples)),image_valid_values=sorted(set(s['presentation_valid']for s in samples)),historical_reader_eligible=raw['eligible'],historical_reasons=raw['reasons'],bridge_windows=windows,scene_valid=json.loads((d/'scene-mark.json').read_text())['observation']['valid'],missing_joint=[x for x in ('joint-main.jsonl','frame-cpu-waits.jsonl','tickets.json')if not(d/x).exists()])
a,b=report['control'],report['async']
comparison=dict(nominal_proxy_ms=[a['nominal_elapsed_divided_closed_trace_count_ms'],b['nominal_elapsed_divided_closed_trace_count_ms']],nominal_proxy_change_percent=100*(b['nominal_elapsed_divided_closed_trace_count_ms']/a['nominal_elapsed_divided_closed_trace_count_ms']-1),ticket_ms=[a['trace_ms_per_publication']['ticket_wait_ns'],b['trace_ms_per_publication']['ticket_wait_ns']],gain_accredited=False,exact_paired_windows=False,limits=['Trace starts at mark activation after any active call; drains at shutdown, with no row timestamps. DONE duration and closed trace count have different endpoints; their quotient is a nominal proxy only.','Bridged subsets use explicit valid before/after boundaries only, with different relative geometry. No interpolation or relaxed historical reader.','PROFILE valid=0/frames=0; image presentation_valid=0. Neither means zero trace publications or zero displayed frames.','Scene observation invalid in both runs; world package alone does not establish save, camera or scene equivalence.','Single run per variant, no repeats. Ticket ends at CP OnSubmit/Flush, not GPU completion. No joint traces: no main/CP overlap or labels proof.','Publications are lift_vc_present invocations (stage5/result0); new image content, guest frames and physical scanout are not counted.'])
save('analysis.json',dict(task='T3690',sessions=report,comparison=comparison));print(json.dumps(dict(comparison=comparison,windows={k:[{q:w[q]for q in ('window_ms','accepted_ms','publications','wall_ms_per_publication','ticket_ms_per_publication')}for w in v['bridge_windows']]for k,v in report.items()}),indent=2))
# Preserve exact selected source/blob identity and relevant numbered excerpts.
j=json.loads((R/'out/t3619/link-selection.json').read_text());sources=[]
for receipt,needles in [('out/t3620/lift_videoout.o.receipt.json',('lift_async_present_enabled','return async_failed','lift_overlay_present')),('out/t3620/lift_async_present_on.o.receipt.json',('lift_render_flip_at','LIFT_EXPERIMENT_ASYNC_PRESENT')),('out/t3556/lift_overlay.o.receipt.json',('g_frame','lift_overlay_present','FPS %.1f')),('out/t3493/backend.cpp.o.receipt.json',('t8_fps_hud.h','state.Presented','hud->record'))]:
 p=R/receipt;r=json.loads(p.read_text());assert r['object']['sha256'] in json.dumps(j);assert sha(R/receipt.removesuffix('.receipt.json'))==r['object']['sha256']; entries=r['sources']+([h for h in r['headers']if h.get('git_path','').endswith('t8_fps_hud.h')])
 for s in entries:
  data=subprocess.check_output(['git','-C',str(W),'show',s['commit']+':'+s['git_path']]);assert hashlib.sha256(data).hexdigest()==s['git_blob_sha256']==s['sha256_before']==s['sha256_after'];lines=data.decode().splitlines()
  ns=needles if s in r['sources'] else ('lift_overlay_get_hud_lines','Present revisions','void Presented')
  excerpts=[dict(line=i+1,text='\n'.join(lines[max(0,i-2):i+4]))for i,l in enumerate(lines)if any(n in l for n in ns)]
  sources.append(dict(receipt=receipt,receipt_sha256=sha(p),commit=s['commit'],path=s['git_path'],sha256=s['git_blob_sha256'],excerpts=excerpts))
assert '-DLIFT_EXPERIMENT_ASYNC_PRESENT=1' in json.loads((R/'out/t3620/lift_async_present_on.o.receipt.json').read_text())['command']
save('fps-source-proof.json',dict(selection_sha256=sha(R/'out/t3619/link-selection.json'),sources=sources,conclusion='Async SubmitFlip returns before the only overlay_present call. Worker calls render_flip_at directly; overlay g_frame remains zero. HUD facade overwrites its internal smooth FPS text with g_frame-based text. FPS=0 is an unfed facade, not absence of presentations.'))

artifacts={}
for label,rel,expected in [('control','out/t3613/RESTORED/T3613-CONTROL-ME1.nro','a09f313e345e1e598c5c2ae451289911429b781ac7b84325baed760053ca1c00'),('async','out/t3619/T3619-ASYNC-ON-ME1.nro','60af5f78e93a05b709ae733bb102b13519fcaa948e8502048f4c1f481a145e9d')]:
 p=R/rel;assert sha(p)==expected
 with p.open('rb') as f:f.seek(64);bid=f.read(16).hex()
 assert bid==report[label]['build'];artifacts[label]=dict(path=rel,sha256=expected,build=bid)
save('receipt.json',dict(task='T3690',artifacts=artifacts,outputs={n:sha(O/n)for n in ('analysis.json','fps-source-proof.json','control-existing-reader.json','async-existing-reader.json','control-image-reader.json','async-image-reader.json')},runtime_modified=False,nro_modified=False,validation='Manifest byte counts and SHA256; unchanged trace and window readers; selected FPS sources checked against Git blobs and compile receipts.'))
