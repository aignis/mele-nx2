"""Local-only verified-session reduction; unavailable measurements remain null."""
from pathlib import Path
import argparse,collections,hashlib,json,re,statistics
p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('output',type=Path);p.add_argument('--views',type=Path);a=p.parse_args()
j=json.loads(a.manifest.read_text());assert j['complete'] and j['files'],'Collection incomplete'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
views=json.loads(a.views.read_text()) if a.views else None
if views:
 for i,v in enumerate(views):
  assert v['start_tick']<v['end_tick']
  if i:assert views[i-1]['end_tick']<=v['start_tick'],'Overlapping views'
def kv(line):
 return {k:int(v) if re.fullmatch(r'-?\d+',v) else float(v) if re.fullmatch(r'-?\d+\.\d+',v) else v for k,v in re.findall(r'(\w+)=(\S+)',line)}
def stats(values):
 if not values:return None
 s=sorted(values)
 return dict(n=len(s),min=s[0],mean=statistics.fmean(s),p50=statistics.median(s),p95=s[min(len(s)-1,int((len(s)-1)*.95))],max=s[-1])
def histogram(values):
 return dict(sorted(collections.Counter(str(max(0,int(v/(1000/60)+.5))) for v in values).items())) if values else None
sessions=collections.defaultdict(list)
for f in j['files']:
 assert f['complete'] and f['verified']
 file=Path(f['local'])
 if not file.is_file():
  parts=f['remote'].split('/');file=a.manifest.parent/parts[3]/parts[4]/parts[-1]
 assert file.stat().st_size==f['bytes'] and sha(file)==f['sha256'],str(file)
 parts=f['remote'].split('/');sessions[(parts[3],parts[4])].append(file)
results=[]
for (build,run),files in sessions.items():
 meta=next(x for x in files if x.name=='session.partial').read_text(errors='replace')
 assert {'build='+build,'run='+run}<=set(meta.split())
 sampler=[];flips={};submit=[];errors=[];raw_frames=[];settings=[];recorder=[]
 for file in files:
  if file.suffix not in ['.log','.partial','.status']:continue
  for lineno,line in enumerate(file.read_text(errors='replace').splitlines(),1):
   if file.name=='t8-telemetry.log' and ' SAMPLER ' in line:
    # T63 repeats tick (a submit counter), error and other names.
    # Parse SAMPLER independently so nested fields cannot replace its header.
    header, body = line.split(' SAMPLER ', 1)
    r=kv(body.split(' T63 ', 1)[0])
    r['tick']=kv(header)['tick']
    if r.get('valid')==1 and r.get('frames',0)>0:sampler.append(r)
   if 'T2600 flip ' in line:
    r=kv(line);key=(r['generation'],r['sequence'])
    assert key not in flips or flips[key]==r,'Conflicting frame telemetry'
    flips[key]=r
   if 'T2567 submit_window ' in line:submit.append(kv(line))
   if 'frame_ns=' in line and 'AUDIO' not in line:raw_frames.append(kv(line))
   if re.search(r'\b(?:PM4|WAIT_REG_MEM|RELEASE_MEM|EOP)\b.*?\b(?:error|failed|timeout|abort)\b|\b(?:error|failed|timeout|abort)\b.*?\bPM4\b',line,re.I):
    errors.append(dict(file=file.name,line=lineno,text=line[:1000]))
   if 'RESOLUTION BOOT' in line:settings.append(line)
   if re.search(r'(?:recorder|T633).*(?:drop|lost|fail)',line,re.I):recorder.append(line[:1000])
 ordered=sorted(sampler,key=lambda r:r['tick']);intervals=[]
 for start,end in zip(ordered,ordered[1:]):
  if end['tick']<=start['tick']:continue
  frames=end['frames']-start['frames'];ns=end['F_ns']-start['F_ns']
  if frames<=0 or ns<0:continue
  clocks={k:[start.get(k),end.get(k)] for k in ['clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz']}
  stable=all(v[0] is not None and v[0]==v[1] for v in clocks.values())
  intervals.append(dict(start_seq=start['seq'],end_seq=end['seq'],start_tick=start['tick'],end_tick=end['tick'],seconds=(end['tick']-start['tick'])/1000,frames=frames,mean_frame_ms=ns/frames/1e6,clocks=clocks,clock_stable=stable,comparison_exclusion=None if stable else 'clock_changed_or_unknown'))
 groups=[]
 for view in views or [dict(name='vista_no_acreditada',start_tick=float('-inf'),end_tick=float('inf'))]:
  begin,end=view['start_tick'],view['end_tick'];inside=lambda r:begin<=r.get('tick',float('inf'))<end
  rows=[r for r in ordered if inside(r)]
  wins=[r for r in intervals if begin<=r['start_tick'] and r['end_tick']<end]
  comparable=[r for r in wins if r['clock_stable']]
  # Flip rows currently have no timestamp: never assign them to a named view.
  fs=[r for r in flips.values() if inside(r)] if views else list(flips.values())
  raw=[r['frame_ns']/1e6 for r in raw_frames if (not views or inside(r)) and isinstance(r.get('frame_ns'),int)]
  groups.append(dict(view=view['name'],view_accredited=bool(views),sample_windows=wins,comparable_sample_windows=comparable,excluded_comparison_windows=[r for r in wins if not r['clock_stable']],comparable_frames=sum(r['frames'] for r in comparable),comparable_seconds=sum(r['seconds'] for r in comparable),comparable_interval_mean_ms=stats([r['mean_frame_ms'] for r in comparable]),frames=sum(x['frames'] for x in wins) if wins else None,frame_histogram_16_667ms=histogram(raw),individual_frame_ms=stats(raw),interval_mean_ms=stats([x['mean_frame_ms'] for x in wins]),interval_mean_histogram_16_667ms=histogram([x['mean_frame_ms'] for x in wins]),labels_deferred=sum(r['labels_deferred'] for r in fs) if fs else None,wait_max_ns=stats([r['wait_max_ns'] for r in fs]),flip_records=len(fs),dropped_frames=max((r['dropped_frames'] for r in fs),default=None),sampler_wait_buckets_ms={k:stats([r[k] for r in rows if isinstance(r.get(k),int)]) for k in ['cpu_main_ms','cpu_cp_ms','gpu_wait_ms','spin_wait_ms','sleep_wait_ms','game_cpu_ms']},responsible_wait_call=None,blocked_vs_active_proof=None,pending_batches_at_wait_start=None,pending_batches_at_wait_end=None,clocks_observed={k:sorted({r[k] for r in rows if k in r}) for k in ['clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz']}))
 submit=sorted({r['timestamp_ns']:r for r in submit}.values(),key=lambda r:r['timestamp_ns']);windows=[]
 for start,end in zip(submit,submit[1:]):
  if end['timestamp_ns']<=start['timestamp_ns']:continue
  delta={k:end[k]-start[k] for k in ['cumulative_total','cumulative_live_wait','cumulative_flips']}
  if min(delta.values())<0:continue
  windows.append(dict(start_ns=start['timestamp_ns'],end_ns=end['timestamp_ns'],submits=delta['cumulative_total'],live_wait=delta['cumulative_live_wait'],present_api_calls=delta['cumulative_flips']))
 results.append(dict(build=build,run=run,views=groups,submit_windows=windows or None,pm4_error_matches=errors,pm4_error_match_count=len(errors),settings=settings,recorder_messages=recorder,untimed_flip_records=sum('tick' not in r for r in flips.values())))
result=dict(task='T2623',input_manifest=str(a.manifest.resolve()),manifest_sha256=sha(a.manifest),sessions=results,limits=['SAMPLER tick is the header millisecond tick, not nested T63 tick. Comparable windows require equal known endpoint clocks; this cannot rule out an unobserved change between samples. Match clock strata and views separately before cross-build comparison.','Null means unavailable, not zero. Zero PM4 matches means no matching logged errors, not proof of no errors.','PROFILE frames/F_ns are cumulative. Their differences yield interval means; interval histogram is not an individual-frame distribution.','Nearest 60Hz period bins use 16.666667ms, not evidence of vsync or GPU bottleneck.','Wait buckets are aggregate instrumented durations; no responsible call or blocked/busy distinction without matching event/CPU evidence.','T2600 lacks per-frame timestamps; cannot place its counters in named views. T2567 windows use their own timestamp_ns; no unproven alignment to sampler tick.','View/camera equivalence and effective dimensions require separate evidence. No overlap inferred from adding CPU times.'])
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print('PASS verified sessions',len(results),'sampler windows',sum(len(v['sample_windows']) for r in results for v in r['views']))
