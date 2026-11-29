"""Launch only a compiler explicitly bound to this capture destination. No external corpus."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile
from capture_input import checked,require,sha,prepare,destination


def run(prepared,producer,binding,out):
 prepared=Path(prepared);b=json.loads(Path(binding).read_text());c=json.loads((prepared/'capture.json').read_text());checked(prepared,c['files'])
 require(not c.get('fixture'),'fixture cannot produce a real variant')
 require(b['build']==c['build'] and b['cache_identity']==c['cache_identity'],'destination compiler mismatch')
 require(b['producer_sha256']==sha(producer),'producer hash mismatch')
 with tempfile.TemporaryDirectory() as scratch:
  info=json.loads(subprocess.check_output([str(Path(producer).resolve()),'--compiler-info'],text=True,env=dict(os.environ,XDG_DATA_HOME=scratch)))
 for key in ['build','cache_identity','delivery_sha256','serializer_version','serializer_sha256','profile_layout_sha256','source_manifest_sha256']:
  require(b[key]==info[key],'compiled binding mismatch: '+key)
 require(c['delivery_sha256']==b['delivery_sha256'],'destination receipt mismatch')
 require(c['serializer_version']==b['serializer_version']==478,'serializer mismatch')
 require(len((prepared/'profile.raw').read_bytes())==info['profile_bytes'],'incompatible destination profile size')
 require(c['profile_sha256']==sha(prepared/'profile.raw'),'capture profile mismatch')
 target=destination(b['delivery_path']);require(target['delivery_sha256']==b['delivery_sha256'],'destination receipt changed')
 with tempfile.TemporaryDirectory() as scratch:
  original=prepare(Path(c['capture_directory']),target,c['run'],c['capture_id'],Path(scratch)/'expected')
 require(original['inputs_sha256']==c['inputs_sha256'] and original['meta_sha256']==c['meta_sha256'],'original capture mismatch')
 require(original['files']==c['files'],'prepared data differs from closed capture')
 require(original['profile_sha256']==c['profile_sha256'],'original capture profile mismatch')
 require(not Path(out).exists(),'fresh generation required')
 env=dict(os.environ);env.pop('T985_CAPTURE',None);env.pop('T985_RANGES',None)
 with tempfile.TemporaryDirectory() as scratch:
  env['XDG_DATA_HOME']=scratch
  subprocess.run([str(Path(producer).resolve()),'--coherent',str(prepared.resolve()),str(Path(out).resolve())],env=env,check=True,timeout=60)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prepared',type=Path,required=True);p.add_argument('--producer',type=Path,required=True);p.add_argument('--compiler-binding',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.prepared,a.producer,a.compiler_binding,a.out)
