"""T2703: reproduce OFF acceptance using T2695, verified startup, operator evidence, then compare #834."""
import hashlib,importlib.util,json,re,subprocess,statistics
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2703';W=Path(__file__).resolve().parents[2]
EXPECTED='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gate(identity,startup,initial_off,only_chord,operator_no_chord,activation):
 return identity and startup and initial_off and only_chord and operator_no_chord and not activation

def startup_check(session,tele,journal,rows,prefix):
 records=[int(x) for x in re.findall(r'journal kind=\w+ record=(\d+)',journal)]
 return bool(rows) and session.startswith(prefix+'\n') and tele.startswith(prefix+'\n') and sorted(rows)==list(range(1,max(rows)+1)) and journal.startswith('115 journal kind=boot record=1 ') and records==list(range(1,len(records)+1))

def main():
 O.mkdir(exist_ok=True);inputs={};analyses={};evidence={}
 identity=json.loads((R/'out/t2695/identity.json').read_text());assert identity['sha256']==EXPECTED
 nro=R/identity['nro'];assert sha(nro)==EXPECTED
 commit='1322890a6d28708e1c55879b2825b3227c39711c';repo=R/'.relevo/worktrees/t2432-collector'
 data=subprocess.check_output(['git','-C',str(repo),'show',commit+':scripts/t2677/extract.py']);snapshot=O/'extractor-t2695.py';snapshot.write_bytes(data)
 ns={};exec(compile(data,str(snapshot),'exec'),ns)
 source_commit='f68da6bcc1583052846486a51474c2425d3670df'
 src={}
 for name in ('lift_nro_io.c','runtime_lift.c'):
  blob=subprocess.check_output(['git','-C',str(W),'show',source_commit+':runtime/switch/source/'+name]);(O/name).write_bytes(blob);src[name]=blob.decode()
 initial='static int g_diag_on;' in src['lift_nro_io.c']
 stores=re.findall(r'__atomic_store_n\(&g_diag_on, (\d)',src['lift_nro_io.c']);assert stores==['0','1']
 refs=subprocess.check_output(['git','-C',str(W),'grep','-n','lift_diag_toggle',source_commit,'--','runtime/switch/source'],text=True);(O/'activation-paths.log').write_text(refs);assert len(refs.splitlines())==3
 only_chord=src['runtime_lift.c'].count('lift_diag_toggle();')==1 and 'HidNpadButton_StickL | HidNpadButton_StickR' in src['runtime_lift.c']
 for label,task,mode in [('off','t2701','off'),('on','t2688','on')]:
  recpath=R/'out'/task/'receipt.json';rec=json.loads(recpath.read_text());p=Path(rec['run_dir']);files=[]
  for f in rec['files']:
   path=Path(f['local']);assert path.stat().st_size==f['bytes'] and sha(path)==f['sha256'];files.append(dict(path=str(path),sha256=f['sha256'],bytes=f['bytes']))
  assert rec['nro_sha256']==EXPECTED
  assert nro.read_bytes()[64:80].hex()==rec['build']
  session=(p/'session.partial').read_text();tele=(p/'t8-telemetry.log').read_text();journal=(p/'candidate115-journal.log').read_text()
  prefix='RUN_BEGIN build='+rec['build']+' run='+rec['run']
  rows={int(re.search(r'SAMPLER seq=(\d+)',l).group(1)):dict(re.findall(r'(\w+)=([^ ]+)',l)) for l in tele.splitlines() if 'SAMPLER seq=' in l}
  records=[int(x) for x in re.findall(r'journal kind=\w+ record=(\d+)',journal)]
  startup=startup_check(session,tele,journal,rows,prefix)
  events=[dict(file=str(f),line=i+1,text=l) for f in p.glob('*.log') for i,l in enumerate(f.read_text(errors='replace').splitlines()) if re.search(r'GFX_DIAG (enabled|disabled)',l)]
  activation=any('GFX_DIAG enabled' in e['text'] for e in events)
  operator=dict(source='Orchestrator T2703 conveys user confirmation',confirmation='User did not press L3+R3 during T2701',independent_log_proof=False)
  accepted=gate(rec['nro_sha256']==EXPECTED,startup,initial,only_chord,True,activation) if mode=='off' else True
  result=ns['analyze'](dict(run_dir=str(p),diagnostic=mode));assert result['eligible'];assert result['identity']==(rec['build'],rec['run'])
  if mode=='off':assert accepted,'OFF prerequisites not met'
  for window in result['windows']:
   extended=[]
   for i in window['intervals']:
    a,b=rows[i['seq']-1],rows[i['seq']];delta={k:int(b[k])-int(a[k]) for k in ('F_ns','gpu_ns','gpu_ts_submits')};assert all(v>=0 for v in delta.values());extended.append(dict(seq=i['seq'],frames=i['frames'],**delta))
   n=sum(i['frames'] for i in extended);sub=sum(i['gpu_ts_submits'] for i in extended)
   window['wall_ms_frame']=sum(i['F_ns'] for i in extended)/1e6/n
   window['gpu_timestamp_ms_frame']=sum(i['gpu_ns'] for i in extended)/1e6/n
   window['gpu_timestamp_ms_submit']=sum(i['gpu_ns'] for i in extended)/1e6/sub if sub else None
   window['extended_intervals']=extended
  for key in ('wall_ms_frame','gpu_timestamp_ms_frame','gpu_timestamp_ms_submit'):
   vals=[w[key] for w in result['windows']];n=sum(w['frames'] for w in result['windows'])
   if key.endswith('submit'):
    sums=[i for w in result['windows'] for i in w['extended_intervals']];weighted=sum(i['gpu_ns'] for i in sums)/1e6/sum(i['gpu_ts_submits'] for i in sums)
   else:weighted=sum(w[key]*w['frames'] for w in result['windows'])/n
   result['metrics'][key]=dict(weighted_ms=weighted,range_ms=max(vals)-min(vals))
  evidence[label]=dict(task=task,run_dir=str(p),build=rec['build'],run=rec['run'],nro_sha256=rec['nro_sha256'],files_verified=files,startup_complete=startup,telemetry_sequence=[min(rows),max(rows)],journal_records=len(records),diagnostic_events=events,operator=operator if mode=='off' else None,off_prerequisites_pass=accepted if mode=='off' else None)
  analyses[label]=result;inputs[label]=dict(receipt=str(recpath),sha256=sha(recpath))
 comparison={}
 for key in ('main','cp','wall_ms_frame','gpu_timestamp_ms_frame','gpu_timestamp_ms_submit'):
  metric='weighted_ms_frame' if key in ('main','cp') else 'weighted_ms';a=analyses['on']['metrics'][key][metric];b=analyses['off']['metrics'][key][metric]
  comparison[key]=dict(on=a,off=b,off_minus_on=b-a,off_change_percent=(b/a-1)*100)
 result=dict(task='T2703',verdict='OFF accepted under T2695; both runs #834 eligible',previous_rejection='T2701 used obsolete ON-only T2683 snapshot plus an invented explicit-OFF-message gate, contrary to T2695 startup-OFF protocol.',inputs=inputs,extractor=dict(commit=commit,path='scripts/t2677/extract.py',snapshot=str(snapshot),sha256=sha(snapshot)),source=dict(commit=source_commit,static_initial_off=initial,diag_stores=stores,sole_call_chord=only_chord,snapshots={n:sha(O/n) for n in src}),evidence=evidence,analyses=analyses,comparison=comparison,limits=['OFF is established jointly by binary identity, static zero initialization, full persisted boot/telemetry start, no enabled event, and operator confirmation; not by log absence alone.','Persisted stream continuity does not guarantee all stdout was recorded; T2701 lacks 72-all-in-one-ME1.log. Operator confirmation is essential.','Initial .bss zero is the C static initialization guarantee; inherited production provenance remains partial per T2695.','Same build, fixed windows and clocks; save/view equivalence depends on operator. Single sequential runs, no independent paired repeats.','F_ns is present-to-present accumulated wall time; GPU timestamps are asynchronous accumulated work, not critical-path GPU time.','No attribution to recorder, driver, CPU subroute or other component; principal/CP changes may include scheduling effects.'])
 (O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');(O/'comparison.json').write_text(json.dumps(comparison,indent=2)+'\n');print(json.dumps(dict(verdict=result['verdict'],comparison=comparison),indent=2))
if __name__=='__main__':main()
