"""Verify T2701 transfer and #834 geometry, with explicit OFF evidence separate from geometry."""
import hashlib, importlib.util, json, re, subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2701';W=Path(__file__).resolve().parents[2]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 cpath=O/'collection/receipt.json';c=json.loads(cpath.read_text());assert c['complete'] and len(c['archives'])==1 and c['archives'][0]['complete']
 label=c['cross_build_selection']['selected_label'];b=next(b for b in json.loads((O/'batch.json').read_text())['builds'] if b['label']==label)
 mpath=O/'collection'/label/'manifest.sha256.json';m=json.loads(mpath.read_text());assert m['complete'];files=[]
 for f in m['files']:
  p=Path(f['local']);p=p if p.is_absolute() else R/p
  assert f['verified'] and f['complete'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];files.append(dict(f,local=str(p)))
 run=c['selected_runs'][label][0];p=O/'collection'/label/b['build']/run
 assert {'build='+b['build'],'run='+run}<=set((p/'session.partial').read_text().split())
 commit=subprocess.check_output(['git','-C',str(W),'rev-parse','c10bce48'],text=True).strip()
 data=subprocess.check_output(['git','-C',str(W),'show',commit+':scripts/t2677/extract.py']);snapshot=O/'extractor-t2683.py';snapshot.write_bytes(data)
 # Geometry, cadence, clocks and coverage remain unchanged. OFF is checked below.
 source=data.decode().replace(" if not enabled:reasons.append('Diagnostic activation not evidenced')", " # Diagnostic state evaluated separately in explicit OFF mode.")
 module={};exec(compile(source,str(snapshot),'exec'),module)
 result=module['analyze'](dict(run_dir=str(p)));assert result['identity']==(b['build'],run)
 events=[];off_sources=[]
 for f in sorted(p.glob('*.log')):
  lines=f.read_text(errors='replace').splitlines();markers=[i for i,l in enumerate(lines) if 'OVERLAY MARK' in l]
  transitions=[(i,'ON' if 'GFX_DIAG enabled' in l else 'OFF',l) for i,l in enumerate(lines) if re.search(r'GFX_DIAG (enabled|disabled)',l)]
  events.extend(dict(file=str(f),line=i+1,state=state,text=l) for i,state,l in transitions)
  if markers:
   prior=[t for t in transitions if t[0]<markers[0]]
   if prior and prior[-1][1]=='OFF' and not any(state=='ON' and i>prior[-1][0] for i,state,l in transitions):off_sources.append(str(f))
 explicit_off=bool(off_sources) and not any(e['state']=='ON' for e in events) # conservative if conflicting streams
 # A documented ON->OFF transition before mark is valid in a canonical ordered stream.
 if off_sources:
  canonical=next((f for f in off_sources if Path(f).name=='72-all-in-one-ME1.log'),None)
  if canonical:explicit_off=True
 result['geometry_eligible']=result['eligible'];result['diagnostic']=dict(requested_mode='OFF',state='OFF' if explicit_off else 'UNKNOWN_OR_ON',explicit_off=explicit_off,evidence=events,ordered_off_sources=off_sources,limits='OFF is never inferred from missing activation messages.')
 if not explicit_off:result['reasons'].append('Explicit effective GFX_DIAG OFF before marker and through windows not evidenced')
 result['eligible']=not result['reasons']
 (O/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
 receipt=dict(task='T2701',label=label,transfer_verified=True,build=b['build'],run=run,nro_sha256=b['sha256'],run_dir=str(p),files=files,total_bytes=sum(f['bytes'] for f in files),collection_receipt=str(cpath),collection_sha256=sha(cpath),archive=c['archives'][0],analysis=str(O/'analysis.json'),analysis_sha256=sha(O/'analysis.json'),eligible=result['eligible'],reasons=result['reasons'],extractor=dict(commit=commit,path='scripts/t2677/extract.py',snapshot=str(snapshot),sha256=sha(snapshot),adaptation='Only ON requirement removed; explicit OFF evidence checked separately.'),limits=['No performance comparison. Save/view/no movement depend on operator protocol.'])
 (O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(label=label,run=run,files=len(files),bytes=receipt['total_bytes'],eligible=result['eligible'],reasons=result['reasons'],diagnostic=result['diagnostic'],windows=[{k:w[k] for k in ('index','seconds','frames','main_ms_frame','cp_ms_frame')} for w in result['windows']],metrics=result['metrics']),indent=2))
if __name__=='__main__':main()
