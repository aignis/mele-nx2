"""T2205: descriptive physical windows; no capture or repeated manifest verification.
python scripts/t2205/table.py ROOT --f2 ROOT/out/t2197-f2
Parser and interval reducer reused from T2201/c4e7f7c4; spread from T2049.
"""
from pathlib import Path
import argparse,json,re,csv,hashlib,importlib.util
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
 out=[]
 for n,l in enumerate(p.read_text(errors='replace').splitlines(),1):
  if ' SAMPLER ' not in l:continue
  d={}
  # First tick belongs to SAMPLER; the trailing T63 payload repeats tick/seq.
  for k,v in re.findall(r'(\w+)=([^\s]*)',l):d.setdefault(k,v)
  d['line']=n;out.append(d)
 return out

def interval(x,y):
 def v(r,k):return int(r[k])
 def diff(k):return v(y,k)-v(x,k)
 seconds=diff('tick')/1000;frames=diff('frames');submits=diff('gpu_ts_submits')
 assert seconds>0 and frames>=0
 out=dict(seq=[v(x,'seq'),v(y,'seq')],lines=[x['line'],y['line']],tick_ms=[v(x,'tick'),v(y,'tick')],seconds=seconds,frames=frames,published_frames_s=frames/seconds,rendered_fps=None)
 for k in ['F_ns','R_ns','scan_ns','gpu_ns','gpu_ts_submits']:
  out['delta_'+k]=diff(k);assert diff(k)>=0
 for k in ['F_ns','R_ns','scan_ns','gpu_ns']:out[k+'_per_frame']=diff(k)/frames if frames else None
 out['gpu_ms_per_completed_submit']=diff('gpu_ns')/1e6/submits if submits else None
 out['sample_cpu_main_ms']=v(y,'cpu_main_ms');out['sample_cpu_cp_ms']=v(y,'cpu_cp_ms')
 out['sample_cpu_main_ms_per_frame']=v(y,'cpu_main_ms')/frames if frames else None
 out['sample_cpu_cp_ms_per_frame']=v(y,'cpu_cp_ms')/frames if frames else None
 return out

p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--f2',type=Path,required=True);a=p.parse_args()
spec=importlib.util.spec_from_file_location('stats',Path(__file__).parents[1]/'t2049/analyze_f1.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
root=a.root;old=root/'out/t2201-physical/analysis.json';assert sha(old)=='414f5f4f69b578e264ba427abf6e7f49297c5380d91a1e617fd456761f6a03c5', 'T2201 sealed analysis changed'
prior=json.loads(old.read_text())
m=json.loads((a.f2/'manifest.sha256.json').read_text());assert m['complete'] and m['file_count']==16
rs=read(a.f2/'t8-telemetry.log');f2=dict(directory=str(a.f2),build=rs[0]['build'],run=rs[0]['run'],intervals=[interval(x,y) for x,y in zip(rs,rs[1:])])
# Capture verification is inherited, not repeated. Parse the new telemetry only.
assert '/'+f2['build']+'/'+f2['run']==m['remote'][len('/me1/runs'):]

def window(label,t,lo,hi):
 ii=[z for z in t['intervals'] if lo<=z['seq'][0] and z['seq'][1]<=hi]
 assert ii and ii[0]['seq'][0]==lo and ii[-1]['seq'][1]==hi
 assert all(z['seconds']<10 and z['frames']>0 for z in ii),'gap or stalled interval'
 frames=sum(z['frames'] for z in ii);secs=sum(z['seconds'] for z in ii)
 gpu=sum(z['delta_gpu_ns'] for z in ii);submits=sum(z['delta_gpu_ts_submits'] for z in ii)
 cpu_main=sum(z['sample_cpu_main_ms'] for z in ii)/frames
 cp=sum(z['sample_cpu_cp_ms'] for z in ii)/frames
 w=dict(label=label,build=t['build'],run=t['run'],seq=[lo,hi],tick_ms=[ii[0]['tick_ms'][0],ii[-1]['tick_ms'][1]],seconds=secs,frames=frames,published_frames_s=frames/secs,main_cpu_ms_frame=cpu_main if all(z['sample_cpu_main_ms']>0 for z in ii) else None,main_cpu_raw_ms_frame=cpu_main,renderer_cpu_ms_frame=cp,gpu_ms_frame=gpu/1e6/frames,gpu_ms_completed_submit=gpu/1e6/submits,completed_submits=submits,scan_ns_frame=sum(z['delta_scan_ns'] for z in ii)/frames,frame_elapsed_ms=sum(z['delta_F_ns'] for z in ii)/1e6/frames,renderer_R_ms_frame=sum(z['delta_R_ns'] for z in ii)/1e6/frames,stationary_scene_certified=False,comparable_delta_percent=None)
 metrics={'published_frames_s':lambda z:z['published_frames_s'],'main_cpu_ms_frame':lambda z:z['sample_cpu_main_ms_per_frame'],'renderer_cpu_ms_frame':lambda z:z['sample_cpu_cp_ms_per_frame'],'gpu_ms_frame':lambda z:z['gpu_ns_per_frame']/1e6,'gpu_ms_completed_submit':lambda z:z['gpu_ms_per_completed_submit'],'scan_ns_frame':lambda z:z['scan_ns_per_frame']}
 w['dispersion']={k:mod.spread([f(z) for z in ii]) for k,f in metrics.items()}
 return w

windows=[]
for i,r in enumerate(prior['reference133']):
 windows.append(window('133 run'+str(i+1)+' late descriptive',r['telemetry'],52 if i==0 else 78,56 if i==0 else 84))
for lo,hi in [(3,10),(18,29),(34,36),(43,46)]:windows.append(window('F1 descriptive',prior['f1'],lo,hi))
for lo,hi in [(3,10),(21,29),(35,42),(55,60)]:windows.append(window('F2 descriptive',f2,lo,hi))
# Clock witnesses are sampled endpoints, not continuous frequency guarantees.
for w in windows:
 if w['label'].startswith('F2'):d=a.f2
 elif w['label'].startswith('F1'):d=root/'out/t2197-f1'
 else:d=next(Path(r['directory']) for r in prior['reference133'] if r['run']==w['run'])
 rr=[r for r in read(d/'t8-telemetry.log') if w['seq'][0]<=int(r['seq'])<=w['seq'][1]]
 w['sampled_clocks_mhz']=sorted({(r.get('clk_cpu_mhz'),r.get('clk_gpu_mhz'),r.get('clk_emc_mhz')) for r in rr})
marker_evidence=[]
for label,d in [('F1',root/'out/t2197-f1'),('F2',a.f2)]:
 matches=[]
 for name in ['overlay.log','terminal.log','t8-telemetry.log']:
  for n,line in enumerate((d/name).read_text(errors='replace').splitlines(),1):
   if re.search(r'PF_DRIVER|PHOTO|PHOTOGRAPH|MARK_NORMANDY|capture_start|capture_end',line,re.I):matches.append(dict(file=name,line=n,text=line))
 marker_evidence.append(dict(label=label,markers=matches,photo_tick_mapping=None))
result=dict(task='T2205',status='DESCRIPTIVE_ONLY',windows=windows,comparisons=[],photo_correspondence=dict(status='NOT_ACCREDITED',reason='No supplied photograph EXIF/timestamp-to-SAMPLER mapping or scene/camera witness. Low rate variance alone does not identify a photographed point.',searched_markers=marker_evidence),verification_reuse=dict(T2201=str(old),T2201_sha256=sha(old),T2201_commit='c4e7f7c4d002e7b1518da211364c0240c9761a69',F2_manifest=str(a.f2/'manifest.sha256.json'),F2_manifest_complete=m['complete'],F2_files=m['file_count'],F2_total_bytes=m['total_bytes'],no_download_or_manifest_file_rehash=True),f2=f2,limits=['All windows descriptive, individually chosen; no matched-camera or cross-build speedup claim.','Published flips are not guaranteed displayed FPS.','Main is sampled OS main handle; zero reads lack validity and map to null in accepted CPU field.','CP CPU read failure can retain previous delta; samples have no per-read validity.','CPU thread times overlap: never add principal and renderer to derive elapsed frame time.','GPU timestamps complete asynchronously; GPU/frame is aggregate normalized by published flips, not critical-path frame latency.','scan_ns is elapsed scanner time, not CPU consumed.','133 source-to-R_ns semantic equivalence is not newly established: separate renderer sampler CPU and raw R_ns.','F2 long intervals 50-51 and 60-61 excluded; clock changes elsewhere preclude global-run comparisons.','Dispersions are sample stdev and CV of individual sampler intervals, not repeated trials.'])
out=root/'out/t2205-physical';out.mkdir(exist_ok=True);(out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
keys=['label','run','seq','seconds','frames','published_frames_s','main_cpu_ms_frame','renderer_cpu_ms_frame','gpu_ms_frame','gpu_ms_completed_submit','scan_ns_frame','frame_elapsed_ms']
with (out/'windows.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=keys+['rate_sd','rate_cv_percent']);w.writeheader()
 for z in windows:w.writerow({**{k:z[k] for k in keys},'rate_sd':z['dispersion']['published_frames_s']['sd'],'rate_cv_percent':z['dispersion']['published_frames_s']['cv_percent']})
print((out/'windows.csv').read_text())
