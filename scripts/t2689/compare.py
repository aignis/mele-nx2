"""Compare only this session's V1 and T2592, with unchanged rule834 windows."""
from pathlib import Path
import hashlib,importlib.util,json,re,sys
W=Path(__file__).resolve().parents[2];root=Path(sys.argv[1]);out=root/'out/t2689';out.mkdir(exist_ok=True)
spec=importlib.util.spec_from_file_location('extract',W/'scripts/t2677/extract.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
sessions={};evidence={}
for label,task in [('v1','t2680'),('t2592','t2688')]:
 receipt=root/'out'/task/'receipt.json';r=json.loads(receipt.read_text());assert r['transfer_verified']
 p=next((root/'out'/task/'collection').rglob('t8-telemetry.log'));files={}
 for f in r['files']:
  path=Path(f['local']);assert f['verified'] and f['complete'];assert path.stat().st_size==f['bytes'];assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256'];files[path.name]=f['sha256']
 s=m.analyze(dict(run_dir=str(p.parent)));assert tuple(s['identity'])==(r['build'],r['run']);sessions[label]=s
 rows={};lines={}
 for n,line in enumerate(p.read_text().splitlines(),1):
  if 'SAMPLER seq=' in line:
   f=dict(re.findall(r'(\w+)=([^ ]+)',line));rows[int(f['seq'])]=f;lines[int(f['seq'])]=n
 config=[]
 for name in ('overlay.log','terminal.log'):
  for n,line in enumerate((p.parent/name).read_text(errors='replace').splitlines(),1):
   if any(x in line for x in ('CONFIG_LOAD','RESOLUTION BOOT','OVERLAY CHANGE','GFX_DIAG enabled','GFX_DIAG disabled')):config.append(dict(file=name,line=n,text=line))
 for w in s['windows']:
  totals={k:0 for k in ('F_ns','gpu_ns','gpu_ts_submits')};endpoints=[]
  for i in w['intervals']:
   a,b=rows[i['seq']-1],rows[i['seq']];endpoints.append(dict(first_line=lines[i['seq']-1],last_line=lines[i['seq']],seq=i['seq']))
   for k in totals:
    delta=int(b[k])-int(a[k]);assert delta>=0;totals[k]+=delta
  w['extra_totals']=totals;w['endpoint_lines']=endpoints
  w['wall_profile_ms_frame']=totals['F_ns']/w['frames']/1e6
  w['gpu_timestamp_ms_frame']=totals['gpu_ns']/w['frames']/1e6 if totals['gpu_ts_submits'] else None
  w['sample_elapsed_ms_frame']=w['seconds']*1000/w['frames']
 n=sum(w['frames'] for w in s['windows']);totals={k:sum(w['extra_totals'][k] for w in s['windows']) for k in ('F_ns','gpu_ns','gpu_ts_submits')}
 s['extra_weighted']=dict(frames=n,seconds=sum(w['seconds'] for w in s['windows']),wall_profile_ms_frame=totals['F_ns']/n/1e6,sample_elapsed_ms_frame=sum(w['seconds'] for w in s['windows'])*1000/n,gpu_timestamp_ms_frame=totals['gpu_ns']/n/1e6 if totals['gpu_ts_submits'] else None,gpu_timestamp_submits=totals['gpu_ts_submits'])
 evidence[label]=dict(receipt=str(receipt),receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),nro_sha256=r['nro_sha256'],files_verified=len(files),settings_lines=config,clocks='998/1007/3200 verified at all selected interval endpoints by extractor; boundary continuity/cadence verified')
comparison=m.compare(sessions)
result=dict(task='T2689',rule=834,sessions=sessions,evidence=evidence,comparison=comparison,limits=['Only this session runs: V1 77e9db54 and T2592 1e63e0cc. No R3 or old controls.','Weighted CPU=sum interval cpu_*_ms / sum frame deltas; no subtraction of interval CPU fields. Profile wall/GPU=sum cumulative deltas / same sum frame deltas.','Original resolution=0 recorded, targets_unverified=1: logs do not prove actual1920x1080 dimensions. Exact save/slot, no camera movement/pause, identical visual state and overlay closure before5s remain operator protocol, not independently proven by logs.','Adjacent windows are correlated, one run per candidate; no order reversal, thermal or scene control demonstrated independently. Passing numerical criterion is a within-session observation, not exclusive causal attribution.','cpu_main_ms is main thread CPU, not aggregate guest CPU. F_ns is elapsed time between present endpoints. GPU is asynchronous timestamp work summed across submissions, not full GPU frame critical path. No rendered FPS claim.'])
(out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n');(W/'metadata/tasks/T2689/comparison.json').write_text(json.dumps(result,indent=2)+'\n')
for label,s in sessions.items():print(label,'eligible',s['eligible'],'metrics',s['metrics'],'extra',s['extra_weighted'])
print('COMPARE',comparison)
