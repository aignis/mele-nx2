"""Launch only a compiler explicitly bound to this capture destination. No external corpus."""
from pathlib import Path
import argparse,json,os,subprocess,tempfile
from capture_input import checked,require,sha
from preflight import BUILD,IDENTITY

def run(prepared,producer,binding,out):
 prepared=Path(prepared);b=json.loads(Path(binding).read_text());c=json.loads((prepared/'capture.json').read_text());checked(prepared,c['files'])
 require(not c.get('fixture'),'fixture cannot produce a real variant')
 require(b['build']==c['build'] and b['cache_identity']==c['cache_identity'],'destination compiler mismatch')
 # This preserved entry is compiled for83.89 requires its own compiler/serializer build.
 require(b['build']==BUILD and b['cache_identity']==IDENTITY,'this producer is bound to83; rebuild for the actual destination')
 require(b['producer_sha256']==sha(producer),'producer hash mismatch')
 require(not Path(out).exists(),'fresh generation required')
 env=dict(os.environ);env.pop('T985_CAPTURE',None);env.pop('T985_RANGES',None)
 with tempfile.TemporaryDirectory() as scratch:
  env['XDG_DATA_HOME']=scratch
  subprocess.run([str(Path(producer).resolve()),'--coherent',str(prepared.resolve()),str(Path(out).resolve())],env=env,check=True,timeout=60)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--prepared',type=Path,required=True);p.add_argument('--producer',type=Path,required=True);p.add_argument('--compiler-binding',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.prepared,a.producer,a.compiler_binding,a.out)
