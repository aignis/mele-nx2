"""Verify the single R3 collection and run unchanged T2683 analyze(), without compare()."""
import hashlib,importlib.util,json,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2690';W=Path(__file__).resolve().parents[2]
EXTRACTOR_COMMIT='c10bce48';EXTRACTOR_PATH='scripts/t2677/extract.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 cpath=O/'collection/receipt.json';c=json.loads(cpath.read_text());assert c['complete'] and len(c['archives'])==1 and c['archives'][0]['complete']
 mpath=O/'collection/r3/manifest.sha256.json';m=json.loads(mpath.read_text());assert m['complete'];files=[]
 for f in m['files']:
  p=Path(f['local']);p=p if p.is_absolute() else R/p
  assert f['verified'] and f['complete'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];files.append(dict(f,local=str(p)))
 runs=c['selected_runs']['r3'];assert len(runs)==1
 b=json.loads((O/'batch.json').read_text())['builds'][0];run=runs[0];p=O/'collection/r3'/b['build']/run
 assert {'build='+b['build'],'run='+run}<=set((p/'session.partial').read_text().split())
 commit=subprocess.check_output(['git','-C',str(W),'rev-parse',EXTRACTOR_COMMIT],text=True).strip()
 data=subprocess.check_output(['git','-C',str(W),'show',commit+':'+EXTRACTOR_PATH]);snapshot=O/'extractor-t2683.py';snapshot.write_bytes(data)
 spec=importlib.util.spec_from_file_location('extract2683',snapshot);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 result=module.analyze(dict(run_dir=str(p)));assert result['identity']==(b['build'],run)
 (O/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
 receipt=dict(task='T2690',transfer_verified=True,build=b['build'],run=run,nro_sha256=b['sha256'],run_dir=str(p),files=files,collection_receipt=str(cpath),collection_sha256=sha(cpath),analysis=str(O/'analysis.json'),analysis_sha256=sha(O/'analysis.json'),eligible=result['eligible'],reasons=result['reasons'],anchor=result['anchor'],windows=result['windows'],extractor=dict(commit=commit,path=EXTRACTOR_PATH,snapshot=str(snapshot),sha256=sha(snapshot)),commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip(),limits=['No comparison performed. Rule834/T2683 applied unchanged.','Operator compliance for save/view, no movement/pause and overlay closing is not independently proven by logs.'])
 receipt['r3_counters']=result['r3_counters'];receipt['r3_objects']=result['r3_objects']
 receipt['object_attribution_available']=bool(result['r3_counters'] and result['r3_objects'])
 v1=json.loads((R/'out/t2680/receipt.json').read_text())
 (O/'comparison-inputs.json').write_text(json.dumps(dict(v1=dict(run_dir=v1['run_dir']),r3=dict(run_dir=str(p))),indent=2)+'\n')
 (O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('ELIGIBLE',result['eligible'],result['reasons']);print('WINDOWS',[(w['index'],w['seconds'],w['frames']) for w in result['windows']])
if __name__=='__main__':main()
