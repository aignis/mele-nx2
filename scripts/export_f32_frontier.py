"""Export the exact GPU source/reference frontier using the PC replay."""
import argparse,hashlib,json,os,subprocess,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--capture',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
exe=a.replay.resolve();capture=a.capture.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
env=os.environ.copy()
for k in list(env):
 if k.startswith('ME1_'):del env[k]
env.update(ME1_LIVE_CHAIN='1',ME1_REPLAY_DIAG='1',ME1_VERIFY_CHAIN_COPY='1',ME1_DISABLE_COPY_CROP='1',ME1_FRONTIER_SEQ='96',ME1_FRONTIER_PREFIX=(out/'seq96-').as_posix())
command=[str(exe),'--job-seq',str(capture)]
with (out/'export.txt').open('w') as log:subprocess.run(command,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
meta=json.loads((out/'seq96-image.json').read_text());assert (meta['seq'],meta['after_draw'],meta['before_draw'])==(96,82,83)
source=(out/'seq96-source-linear.bin').read_bytes();reference=(out/'seq96-reference-linear.bin').read_bytes();assert source==reference and len(source)==meta['bytes'] and hashlib.sha256(source).hexdigest()==meta['source_sha256']
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return {'bytes':p.stat().st_size,'sha256':h.hexdigest()}
manifest={'capture':str(capture),'capture_identity':digest(capture),'replay':str(exe),'replay_identity':digest(exe),'command':command,'environment':{k:v for k,v in env.items() if k.startswith('ME1_')},'frontier':meta,'files':{p.name:digest(p) for p in out.glob('seq96-*') if p.is_file()}}
(out/'export-provenance.json').write_text(json.dumps(manifest,indent=2)+'\n');print('FRONTIER_EXPORTED',len(source),'bytes, source before copy and reference after copy')
