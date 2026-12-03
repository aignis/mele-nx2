"""Verify P26 collection, run exact T2706 comparator, and preserve bounded visual-log evidence."""
import hashlib,json,re,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2707'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 cpath=O/'collection/receipt.json';c=json.loads(cpath.read_text());assert c['complete'] and len(c['archives'])==1 and c['archives'][0]['complete']
 b=json.loads((O/'batch.json').read_text())['builds'][0];m=json.loads((O/'collection/p26/manifest.sha256.json').read_text());assert m['complete'];files=[]
 for f in m['files']:
  p=Path(f['local']);p=p if p.is_absolute() else R/p
  assert f['verified'] and f['complete'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];files.append(dict(f,local=str(p)))
 run=c['selected_runs']['p26'][0];p=O/'collection/p26'/b['build']/run;prefix='RUN_BEGIN build='+b['build']+' run='+run
 assert (p/'session.partial').read_text().startswith(prefix+'\n') and (p/'t8-telemetry.log').read_text().startswith(prefix+'\n')
 tele=(p/'t8-telemetry.log').read_text();seqs=[int(x) for x in re.findall(r'SAMPLER seq=(\d+)',tele)];assert seqs==list(range(1,max(seqs)+1))
 journal=(p/'candidate115-journal.log').read_text();assert journal.startswith('115 journal kind=boot record=1 ')
 visual=[];errors=[];diag=[];load=[]
 for f in sorted(p.glob('*.log')):
  for n,line in enumerate(f.read_text(errors='replace').splitlines(),1):
   e=dict(file=f.name,line=n,text=line[:1400])
   if re.search(r'morado|lila|purple|glitch',line,re.I):visual.append(e)
   if re.search(r'GFX_DIAG (enabled|disabled)',line):diag.append(e)
   if re.search(r'Vulkan.*(?:error|fail)|VK_ERROR|assertion|fatal|device.?lost|pipeline.*fail',line,re.I):errors.append(e)
   if re.search(r'(?:load2|carga2|LOAD_BEGIN|LOAD_END)|load.*(?:begin|end)',line,re.I):load.append(e)
 assert not any('GFX_DIAG enabled' in e['text'] for e in diag)
 receipt=dict(task='T2707',transfer_verified=True,build=b['build'],run=run,nro_sha256=b['sha256'],run_dir=str(p),files=files,total_bytes=sum(f['bytes'] for f in files),collection_receipt=str(cpath),collection_sha256=sha(cpath),archive=c['archives'][0],startup=dict(run_begin=True,sampler_seq=[min(seqs),max(seqs)],journal_boot=True),diagnostic=dict(mode='off',basis='T2705 active protocol, static OFF startup retained from T2592; no enabled event',events=diag,operator='P26 completed as reported by orchestrator; detailed no-chord compliance not independently recorded'),comparator=dict(path=str(R/'out/t2706/compare.py'),sha256=sha(R/'out/t2706/compare.py')))
 (O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 # Search log evidence before running the performance comparison.
 visual_report=dict(task='T2707',scope='All collected P26 *.log files; bounded existing T2698/T2703/T2706 evidence and decision817',direct_visual_matches=visual,error_matches=errors,load_matches=load,decision817='2026-12-03 11:46: glitch lila separado, prioridad media; predates T2698 candidate',operator_evidence='T2707 assignment reports purple glitch at carga2; no screenshot or precise event timestamp provided',coincidence='Similar color symptom reported earlier per817; equivalence of fault is not demonstrated',cause='Not accredited by text logs or timing coincidence',limits=['No image/frame capture in collected logs; no complete visual correctness claim.','No exact carga2 event/time is inferred from arbitrary load/pipeline text.','No absence of visual defect is inferred from absence of purple/glitch messages.'])
 prior=[]
 for task in ('t2701','t2688','t2690'):
  old=json.loads((R/'out'/task/'receipt.json').read_text());log=Path(old['run_dir'])/'t8-upstream.log'
  prior.extend(dict(task=task,file=str(log),line=n+1,text=l) for n,l in enumerate(log.read_text(errors='replace').splitlines()) if 'GetInstanceLayers' in l)
 visual_report['prior_same_startup_warning']=prior
 visual_report['error_classification']='Two reserve.fatal boot lines are file reservations; GetInstanceLayers warning also occurs in T2701/T2688/T2690. No causal link to carga2 established.'
 (O/'visual-evidence.json').write_text(json.dumps(visual_report,indent=2)+'\n')
 (O/'compare-t2706.py').write_bytes((R/'out/t2706/compare.py').read_bytes())
 subprocess.run(['python',str(O/'compare-t2706.py'),str(R),'--candidate-receipt',str(O/'receipt.json'),'--candidate-build',b['build'],'--output',str(O/'comparison.json')],check=True)
 result=json.loads((O/'comparison.json').read_text());summary=dict(run=run,files=len(files),bytes=receipt['total_bytes'],eligible=result['candidate']['eligible'],reasons=result['candidate']['reasons'],windows=[dict(index=w['index'],seconds=w['seconds'],frames=w['frames']) for w in result['candidate']['windows']],comparison={k:{n:v[n] for n in ('control','candidate','reduction_percent','internal_range_bound','above_internal_variation','all_independent_omissions_positive')} for k,v in result['comparison'].items()},visual_matches=len(visual),error_matches=len(errors),load_matches=len(load))
 (O/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
