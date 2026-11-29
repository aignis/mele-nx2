"""Validate an untouched physical89 run and attempt the first accepted variant."""
from pathlib import Path
import argparse,collections,contextlib,hashlib,json,re,sys,traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t985'))
from capture_input import destination,prepare,sha,require
from run_capture import run

def main():
 p=argparse.ArgumentParser();p.add_argument('--captures',type=Path,required=True);p.add_argument('--delivery',type=Path,required=True);p.add_argument('--compiler',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 originals={str(x.relative_to(a.captures)):sha(x) for x in a.captures.rglob('*') if x.is_file()}
 manifest=json.loads((a.captures/'manifest.sha256.json').read_text())
 for f in manifest['files']:
  path=Path(f['local']);require(path.resolve().is_relative_to(a.captures.resolve()),'manifest path outside capture');require(path.stat().st_size==f['bytes'] and sha(path)==f['sha256'],'FTP receipt mismatch: '+str(path))
 target=destination(a.delivery);run_id=manifest['remote'].rstrip('/').split('/')[-1]
 require(re.fullmatch('[0-9a-f]{32}',run_id),'run identity');require(('RUN_BEGIN build='+target['build']+' run='+run_id) in (a.captures/'session.partial').read_text(),'session identity')
 accepted=[];rejected=[];profiles=collections.Counter()
 for capture in sorted(a.captures.glob('shader-input-*'),key=lambda x:int(x.name.rsplit('-',1)[1])):
  try:
   result=prepare(capture,target,run_id,capture.name,a.out/capture.name)
   require(not result['fixture'],'physical capture marked fixture');profiles[result['profile_sha256']]+=1
   accepted.append(dict(capture=capture.name,profile_sha256=result['profile_sha256'],validation=result))
  except Exception as e:rejected.append(dict(capture=capture.name,error=type(e).__name__,reason=str(e),stdout=getattr(e,'stdout',None),stderr=getattr(e,'stderr',None)))
 result=dict(build=target['build'],run=run_id,accepted=len(accepted),rejected=len(rejected),rejection_reasons=dict(collections.Counter(x.get('stderr') or x['reason'] for x in rejected)),captures=accepted,rejections=rejected,profiles=dict(profiles),originals_unchanged=False,translation_attempt=None,GPU_validated=False,package_generated=False)
 (a.out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print('VALIDATED',len(accepted),'REJECTED',len(rejected),result['rejection_reasons'],flush=True)
 if accepted:
  capture=accepted[0]['capture'];attempt=dict(capture=capture)
  try:
   # Keep native stdout/stderr and Python rejection traceback in a repeatable CLI log.
   run(a.out/capture,a.compiler/'driver/producer',a.compiler/'compiler-binding.json',a.out/'generation')
   attempt.update(status='PASS',files={str(x.relative_to(a.out/'generation')):dict(bytes=x.stat().st_size,sha256=sha(x)) for x in (a.out/'generation').rglob('*') if x.is_file()})
  except Exception as e:attempt.update(status='FAIL',error=type(e).__name__,reason=str(e));traceback.print_exc()
  result['translation_attempt']=attempt
 require(originals=={str(x.relative_to(a.captures)):sha(x) for x in a.captures.rglob('*') if x.is_file()},'original captures changed')
 result['originals_unchanged']=True;(a.out/'originals-sha256.json').write_text(json.dumps(originals,indent=2)+'\n');(a.out/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print('ATTEMPT',result['translation_attempt'],flush=True)
if __name__=='__main__':main()
