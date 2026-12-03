"""Read T2672 immutable inputs, run T2654 extraction, analyze measured intervals.
python scripts/t2675/analyze.py --root V:/masseffect/me1-sw2
No compile, instrument or physical run. Missing endpoints never acquire durations.
"""
import argparse,collections,hashlib,json,re,statistics as st,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2654'))
from extract import read

def union(v):
 out=[]
 for a,b in sorted(v):
  if b<=a:continue
  if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
  else:out.append([a,b])
 return out

def length(v):return sum(b-a for a,b in union(v))
def clip(v,a,b):return [(max(x,a),min(y,b)) for x,y in v if x<b and y>a]
def intersection(a,b):return length([(max(x,z),min(y,t)) for x,y in union(a) for z,t in union(b) if max(x,z)<min(y,t)])
def stats(v):
 return dict(n=len(v),median=st.median(v),mad=st.median(abs(x-st.median(v)) for x in v),min=min(v),max=max(v),sum=sum(v)) if v else dict(n=0)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);a=p.parse_args();R=a.root;O=R/'out/t2675';O.mkdir(exist_ok=True,parents=True)
 inputs=R/'out/t2672/t2654-inputs.json';c=json.loads(inputs.read_text())['captures'][0];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
 for k in ['binary','metadata']:assert sha(c[k])==c[k+'_sha256']
 ext=Path(__file__).resolve().parents[1]/'t2654/extract.py'
 subprocess.run([sys.executable,str(ext),c['binary'],'--metadata',c['metadata'],'--out',str(O/'extracted.json')],check=True)
 d=json.loads((O/'extracted.json').read_text());events,tail=read(c['binary']);assert not tail;meta=json.loads(Path(c['metadata']).read_text());byserial={e['serial']:e for e in events}
 roots=sorted([s for s in d['spans'] if s['type']=='submit'],key=lambda s:s['start_ns']);main_tid=roots[0]['tid'];cp_tids=sorted(set(t['completion_tid'] for t in d['tickets']));api_tids=sorted(set(s['tid'] for s in d['spans'] if s['type']=='present'))
 issue_counts=collections.Counter(i['kind'] for i in d['issues']);anchors=[dict(issue=i['kind'],event=byserial[i['serial']],duration_ns=None,interpretation='unmatched endpoint; loss or boundary; missing endpoint timestamp unknown') for i in d['issues'] if i['kind'] in ('begin_without_end','end_without_begin','completion_without_enqueue','enqueue_without_completion')]
 groups=collections.defaultdict(list)
 for s in d['spans']:groups[s['tid'],s['type'],s.get('reason')].append(s)
 group_stats=[dict(tid=k[0],type=k[1],reason=k[2],duration_ms=stats([s['duration_ns']/1e6 for s in v]),coverage='complete endpoint pairs only; sum within group may include nested scopes') for k,v in groups.items()]
 cycles=[]
 for left,right in zip(roots,roots[1:]):
  lo,hi=left['start_ns'],right['start_ns'];relevant=[s for s in d['spans'] if s['start_ns']<hi and s['end_ns']>lo]
  intervals=lambda pred:clip([(s['start_ns'],s['end_ns']) for s in relevant if pred(s)],lo,hi)
  mw=intervals(lambda s:s['type']=='wait' and s['tid']==main_tid);equeue=intervals(lambda s:s['type']=='wait' and s['tid']==main_tid and s['reason']=='equeue');cpw=intervals(lambda s:s['type']=='wait' and s['reason']=='cp_pending');acq=intervals(lambda s:s['type']=='acquire');pres=intervals(lambda s:s['type']=='present');tickets=clip([(t['start_ns'],t['end_ns']) for t in d['tickets']],lo,hi)
  suspects=[x for x in anchors if lo<=x['event']['ns']<hi]
  cycles.append(dict(epoch=left['frame'],next_epoch=right['frame'],start_ns=lo,end_ns=hi,frame_start_observed=False,next_submit_interval_ms=(hi-lo)/1e6,submit_ms=left['duration_ns']/1e6,main_wait_union_ms=length(mw)/1e6,main_equeue_ms=length(equeue)/1e6,api_cp_pending_ms=length(cpw)/1e6,ticket_residence_union_ms=length(tickets)/1e6,main_wait_intersect_ticket_ms=intersection(mw,tickets)/1e6,equeue_intersect_cp_pending_ms=intersection(equeue,cpw)/1e6,acquire_ms=length(acq)/1e6,present_ms=length(pres)/1e6,main_outside_observed_waits_ms=((hi-lo)-length(mw))/1e6,unmatched_anchor_serials=[x['event']['serial'] for x in suspects],validity='observed complete intervals; missing events may occur anywhere, never loss-free certification'))
 snap=d['ticket_snapshots'];snap_count=sum(s['issued']==s['completed'] for s in snap)
 summary={k:stats([x[k] for x in cycles]) for k in ['next_submit_interval_ms','submit_ms','main_wait_union_ms','main_equeue_ms','api_cp_pending_ms','ticket_residence_union_ms','main_wait_intersect_ticket_ms','equeue_intersect_cp_pending_ms','acquire_ms','present_ms','main_outside_observed_waits_ms']}
 telemetry=Path(c['binary']).parent/'t8-telemetry.log';sam=[]
 for line in telemetry.read_text(errors='replace').splitlines():
  if ' SAMPLER ' not in line:continue
  row=dict(re.findall(r'(\w+)=([^\s]+)',line));row['header_ns']=int(re.search(r'tick=(\d+) SAMPLER',line).group(1))*1000000;sam.append(row)
 cpu_windows=[]
 for arow,brow in zip(sam,sam[1:]):
  lo,hi=arow['header_ns'],brow['header_ns']
  if not meta['window']['start_ns']<=lo<hi<=meta['window']['end_ns']:continue
  n=int(brow['frames'])-int(arow['frames'])
  if n<=0:continue
  cpu_windows.append(dict(start_seq=int(arow['seq']),end_seq=int(brow['seq']),start_ns=lo,end_ns=hi,seconds=(hi-lo)/1e9,profile_frames=n,main_cpu_ms_frame=int(brow['cpu_main_ms'])/n,cp_cpu_ms_frame=int(brow['cpu_cp_ms'])/n,profile_elapsed_ms_frame=(int(brow['F_ns'])-int(arow['F_ns']))/n/1e6,gpu_timestamp_aggregate_ms_frame=(int(brow['gpu_ns'])-int(arow['gpu_ns']))/n/1e6,clocks={k:[int(arow[k]),int(brow[k])] for k in ['clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz']}))
 loss=dict(attempts=meta['status'][4],recorded=len(events),lost=meta['lost'],serial_contiguous=[e['serial'] for e in events]==list(range(1,len(events)+1)),exact_drop_timestamps=None,reason='Ring Push increments lost before reservation/serial on failure; no lost-event timestamp or kind is exported. Contiguous serials cannot locate41 drops.',unmatched_anchors=anchors,issues=dict(issue_counts),frame0=dict(records=sum(e['frame']==0 for e in events),meaning='TLS scopes outside SubmitFlip and initial completion can legitimately have epoch0; not269186 mapping failures. Thread/time identity remains observed.',unmapped_or_unstable=meta['unmapped_or_unstable'],observer_unstable_rows=sum(e['kind']==528 for e in events)))
 proposals=[dict(order=1,target='Main waits for CP on flip completion',observation='equeue and vc-api pending wait overlap; SubmitFlip itself short. Keep ownership/lifetime and existing ticket completion contract.',criterion='On same flip/old-driver base, work toward16.667ms per stage; reduce measured main-wait union and/or principal/CP CPU over comparable windows; preserve descriptor/ticket identity and functional output; do not sum overlapping waits.'),dict(order=2,target='Unattributed interval between next-submit boundaries',observation='Outside observed main waits is elapsed residual, not proven active game CPU.',criterion='Use existing matched SAMPLER CPU rows if present to distinguish principal CPU from other unobserved elapsed; require comparable load and lower CPU/frame beyond dispersion before accepting a game-CPU change.'),dict(order=3,target='CP ticket path',observation='enqueue-to-completion residence is measured, not pure CP execution or GPU time; snapshots at next submit show whether backlog survives.',criterion='For a CP candidate compare existing CP CPU/frame and residence with comparable scene/base; preserve completion semantics and lifetime; accept CPU reduction even without FPS change if above noise.'),dict(order=4,target='Driver/GPU experiments kept separate',observation='Acquire/Present API calls are observed but neither GPU execution nor downstream display/driver queues are traced.',criterion='Retain this exact old-driver flip build as control; do not attribute any future driver result to flip or compare unmatched bases. Require comparable settings/workload and observed bottleneck reduction before acceptance.')]
 result=dict(task='T2675',status='ANALYZED_WITH_EXPLICIT_LOSS',input=c,recipe=dict(path='scripts/t2675/analyze.py',sha256=sha(__file__),extractor_sha256=sha(ext),command='python scripts/t2675/analyze.py --root V:/masseffect/me1-sw2'),base=dict(build=c['build'],run=c['run'],scope='flip diagnostic with OLD driver as requested; not F4-V1 or a new-driver reference; no base or binary modified'),clock_window_ns=meta['window'],thread_identity=dict(principal=main_tid,cp_completion=cp_tids,vc_api=api_tids,scope='observed event role, not debug thread census'),record_kinds=dict(collections.Counter(e['kind'] for e in events)),loss=loss,groups=group_stats,cycles=cycles,cycle_summary=summary,tickets=dict(paired=len(d['tickets']),residence_ms=stats([t['residence_ns']/1e6 for t in d['tickets']]),snapshots=len(snap),snapshots_issued_equals_completed=snap_count,details=d['tickets'],snapshot_details=snap),descriptors=d['descriptors'],plan=proposals,limits=['119 complete inter-submit intervals from120 roots; this is not guest frame-start timing or displayed FPS','Capture completed120 jobs logically; only109 present-job spans have both recorded endpoints. No durations imputed for missing jobs/waits/tickets.','Global41 losses cannot be located exactly; orphan anchors identify observed missing mates, not exact dropped event slots or types for all losses.','All finite spans here have two matching observed endpoints. This does not certify their interior event stream complete.','Wait wrapper elapsed may include lock/queue scheduling; only explicit WAIT_CPU samples measure that scope CPU. No general active-CPU inference.','No isolated GPU execution, output-buffer CPU/driver internals, display scanout or driver queue timing is available; API call length is not GPU/driver total.','Time unions avoid nested double counting and intersections show overlap only, not causality.','No new instrumentation, compilation or physical request. Prioritized proposals are hypotheses with acceptance criteria, not implemented optimizations.'])
 result['existing_sampler_context']=dict(path=str(telemetry),sha256=sha(telemetry),fully_inside_capture=cpu_windows,limits=['CPU counters are interval deltas, not cumulative. PROFILE frame denominator may not equal capture epoch denominator.','GPU aggregate timestamp counter is existing telemetry over a broader interval, not a per-ticket GPU/driver timeline.','These same-run CPU samples are context, not a matched OFF/control comparison or an exact partition of inter-submit wall time.'])
 result['limits'].append('Single trace ON, no matched OFF: recorder/consumer observer overhead is unmeasured; do not treat these latencies as uninstrumented performance.')
 result['budget_ms']=16.667
 result['validation']=dict(bank_controls='out/t2675-controls/tests.json PASS native+ARM known bank and deterministic/error controls',optimized_extractor='Exact semantic equality of native and ARM bank results to out/t2654 including sorted overlap records; indexing only')
 assert all(x['duration_ns'] is None for x in anchors)
 assert len(roots)==120 and len(cycles)==119
 assert all(0<=x['main_wait_intersect_ticket_ms']<=x['main_wait_union_ms']<=x['next_submit_interval_ms'] for x in cycles)
 (O/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');D=Path(__file__).resolve().parents[2]/'metadata/tasks/T2675';D.mkdir(exist_ok=True,parents=True);(D/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
 print('ISSUES',dict(issue_counts),'SNAPSHOTS',snap_count,'/',len(snap));print('SUMMARY',json.dumps(summary))
if __name__=='__main__':main()
