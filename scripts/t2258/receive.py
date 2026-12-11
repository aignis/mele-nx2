"""F3 OFF reception; extends T2214 checks. No compilation, link, launch or FTP."""
import argparse,hashlib,importlib.util,json,shlex
from pathlib import Path
W=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t2214_receive',W/'scripts/t2214/receive.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
def validate(m,r):
 assert m['profiler'] is False and m['runtime_trace'] is False and m['renderer_trace'] is False,'All instrumentation must be OFF'
 assert m['generator']['commit']==r['generator_commit'],'Published generation pin changed; require explicit updated recipe'
 assert m['generation_manifests']=={k:v['sha256'] for k,v in r['generation_pins'].items()},'Generation/transformation manifest binding missing'
 for target in ['switch','thor']:
  for x in m['targets'][target]['objects']+m['targets'][target]['support']:
   assert not any(part in Path(x['path']).parts for part in ['t2248-diagnostic','t2234-trace-switch','t2221-runtime-trace','t2247-trace-controller','t2230-trace'])
   rec=json.loads(Path(x['receipt']).read_text())
   assert rec['profiler'] is False and rec['runtime_trace'] is False and rec['renderer_trace'] is False,'Receipt instrumentation identity required'
 return old.validate(m,r)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();rp=W/'metadata/tasks/T2258/recipe.json';r=json.loads(rp.read_text());m=json.loads(a.manifest.read_text());result=validate(m,r)
 assert not a.out.exists(),'Refuse overwrite';a.out.mkdir(parents=True)
 for target,d in result.items():(a.out/(target+'-corpus.rsp')).write_text('\n'.join(shlex.quote(x) for x in d['objects'])+'\n')
 (a.out/'validated-inputs.json').write_text(json.dumps(dict(status='INPUTS_VALIDATED_NOT_LINKED_RUNTIME_ABI_CLOSURE_PENDING',generation_id=m['generation_id'],recipe_sha256=old.sha(rp),manifest_sha256=old.sha(a.manifest),targets=result,pending=r['blockers']),indent=2)+'\n');print('PASS reception only; OFF runtime/ABI closure and all final gates pending')
if __name__=='__main__':main()
