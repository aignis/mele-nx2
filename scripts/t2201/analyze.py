"""Read-only physical SAMPLER reduction; cumulative counters differ from CPU deltas.
Usage: python scripts/t2201/analyze.py ROOT [--f2 DIRECTORY]
"""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,statistics
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--f2',type=Path);a=p.parse_args()
# Reuse existing dispersion reducer, without invoking its THOR-specific analyzer.
spec=importlib.util.spec_from_file_location('thor',Path(__file__).parents[1]/'t2049/analyze_f1.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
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

def analyze(d,windows=()):
 log=d/'t8-telemetry.log';rs=read(log);ints=[interval(x,y) for x,y in zip(rs,rs[1:])]
 candidates=[]
 for lo,hi in windows:
  chosen=[z for z in ints if z['seq'][0]>=lo and z['seq'][1]<=hi];x=next(r for r in rs if int(r['seq'])==lo);y=next(r for r in rs if int(r['seq'])==hi)
  w=interval(x,y)
  for role in ['main','cp']:
   w['cpu_'+role+'_ms_per_frame']=sum(z['sample_cpu_'+role+'_ms'] for z in chosen)/w['frames']
  w['cpu_main_raw_ms_per_frame']=w['cpu_main_ms_per_frame']
  if any(z['sample_cpu_main_ms']==0 for z in chosen):w['cpu_main_ms_per_frame']=None
  for k in list(w):
   if k.startswith('sample_cpu_'):del w[k]
  w['rate_spread']=mod.spread([z['published_frames_s'] for z in chosen]);w['stationary_scene_certified']=False
  w['interpretation']='Descriptive candidate only; scene/camera and no-input witness absent. Zero CPU sample lacks per-read validity.'
  candidates.append(w)
 return dict(directory=str(d),telemetry_sha256=sha(log),samplers=len(rs),build=rs[0]['build'],run=rs[0]['run'],intervals=ints,candidate_windows=candidates)
root=a.root;out=root/'out/t2201-physical';out.mkdir(exist_ok=True)
manifest=root/'out/t2197-f1/manifest.sha256.json'
m=json.loads(manifest.read_text());verified=[]
for f in m['files']:
 q=root/'out/t2197-f1'/Path(f['local'].replace('\\','/')).name
 assert q.stat().st_size==f['bytes'] and sha(q)==f['sha256'],q
 verified.append(dict(name=q.name,sha256=sha(q),bytes=q.stat().st_size))
f1=analyze(root/'out/t2197-f1',[(3,10),(18,29),(34,36),(43,46)])
idx=root/'out/physical-results-20261201/index.json';index=json.loads(idx.read_text());refs=[]
for r in index['runs']:
 if r['build']!='0a0188029f3b5ef2f4e10a360d589b1f':continue
 d=Path(r['local_directory']);checks=[]
 for f in r['files']:
  q=Path(f['local']);checks.append(q.exists() and q.stat().st_size==f['bytes'] and sha(q)==f['sha256'])
 refs.append(dict(build=r['build'],run=r['run'],directory=str(d),receipt_sha256=sha(idx),receipt_files_verified=all(checks),file_count=len(checks),telemetry=analyze(d) if (d/'t8-telemetry.log').exists() else None))
result=dict(task='T2201',status='DESCRIPTIVE_WINDOWS_COMPARISON_PENDING',f1=f1,f1_verification=dict(manifest_sha256=sha(manifest),files=verified),reference133=refs,f2=analyze(a.f2) if a.f2 else None,comparisons=[],pending=['Comparable scene/camera/save witness for 133/F1/F2','Rendered FPS not present; published-frame rate is reported separately','F2 local run path from E4','Main/guest identity and CPU-read validity for zero main samples'],semantics={'F_ns':'Cumulative elapsed time between published flips, not main CPU','R_ns':'Cumulative CP CPU ticks at publication, frozen F1 backend.cpp:598-632','scan_ns':'Cumulative scanner elapsed ns; not CPU ticks','gpu_ns':'Cumulative completed asynchronous GPU timestamp intervals; normalized separately per completed submit and published frame','cpu_main_ms':'Per-sampler OS main thread CPU delta, summed across endpoints; not differenced','cpu_cp_ms':'Per-sampler CP CPU delta; failure may retain previous delta (lift_thread_cpu_fmt.h)','windows':'Heuristic descriptive segments; no stationary scene acceptance or cross-build speedup'},reuse={'dispersion':'scripts/t2049/analyze_f1.py::spread','reducer_sha256':sha(Path(mod.__file__))})
(out/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'windows':f1['candidate_windows'],'133':[{k:v for k,v in r.items() if k!='telemetry'} for r in refs]},indent=2))
