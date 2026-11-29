"""Synthetic adapter tests; never certify a physical capture or generated shader."""
from pathlib import Path
import argparse,json,hashlib,shutil,struct,subprocess,tempfile,os
from capture_input import load,prepare,reader,destination
from run_capture import run

def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--decoder',type=Path,required=True);p.add_argument('--producer',type=Path,required=True);p.add_argument('--target-delivery',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 real=destination(a.target_delivery)
 def hashes(d):
  (d/'hashes').write_text('T1059-v1 sha1\ninputs '+hashlib.sha1((d/'inputs').read_bytes()).hexdigest()+'\nmeta478 '+hashlib.sha1((d/'meta478').read_bytes()).hexdigest()+'\n')
 with tempfile.TemporaryDirectory() as temp:
  root=Path(temp);base=root/'shader-input-0';shutil.copytree(a.fixture,base)
  data=(base/'inputs').read_bytes();rd=reader.Reader(data);rd.num('I');build,run_id,cache=rd.blob().decode(),rd.blob().decode(),rd.blob().decode();rd.num();rd.num();rd.num();rd.blob();rd.blob();start=rd.i;rd.blob();end=rd.i
  # Explicitly synthetic profile shape for loading, never a claimed Switch profile.
  (base/'inputs').write_bytes(data[:start]+struct.pack('<Q',60)+bytes(60)+data[end:]);hashes(base)
  target=dict(build=build,cache=cache,decoder=a.decoder,profile_bytes=60,fixture=True)
  prepared=a.out/'prepared-fixture';source=prepare(base,target,run_id,'shader-input-0',prepared)
  with (a.out/'native-load.log').open('w') as f:subprocess.run([str(a.producer),'--coherent-check',str(prepared),'unused'],check=True,stdout=f,stderr=f,env=dict(os.environ,XDG_DATA_HOME=str(a.out)))
  rejects=[]
  def reject(label,fn):
   try:fn()
   except (ValueError,AssertionError,OSError,subprocess.CalledProcessError):rejects.append(label)
   else:raise RuntimeError('accepted negative '+label)
  reject('wrong-run',lambda:load(base,target,'other-run','shader-input-0'))
  reject('wrong-build',lambda:load(base,target|dict(build='0'*32),run_id,'shader-input-0'))
  reject('wrong-cache-identity',lambda:load(base,target|dict(cache='f'*64),run_id,'shader-input-0'))
  reject('wrong-capture-id',lambda:load(base,target,run_id,'shader-input-1'))
  reject('missing-profile',lambda:load(a.fixture,target,run_id,'shader-input-0'))
  reject('fixture-is-not-89',lambda:load(base,real,run_id,'shader-input-0'))
  for label in ['missing-complete','hash-tamper','truncated-meta','mixed-meta']:
   d=root/label/'shader-input-0';shutil.copytree(base,d)
   if label=='missing-complete':(d/'complete').unlink()
   if label=='hash-tamper':(d/'inputs').write_bytes((d/'inputs').read_bytes()+b'x')
   if label in ['truncated-meta','mixed-meta']:
    meta=(d/'meta478').read_bytes();(d/'meta478').write_bytes(meta[:16] if label=='truncated-meta' else meta[:8]+struct.pack('<Q',999)+meta[16:]);hashes(d)
   reject(label,lambda:load(d,target,run_id,'shader-input-0'))
  binding=a.out/'fixture-binding.json';binding.write_text(json.dumps(dict(build=build,cache_identity=cache,producer_sha256=hashlib.sha256(a.producer.read_bytes()).hexdigest())))
  reject('fixture-generation-prohibited',lambda:run(prepared,a.producer,binding,a.out/'forbidden'))
  reject('external-corpus-prohibited',lambda:subprocess.run([str(a.producer),'--coherent-check',str(prepared),'unused'],env=dict(os.environ,T985_CAPTURE='/forbidden',T985_RANGES='/forbidden',XDG_DATA_HOME=str(a.out)),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
  original=json.loads((prepared/'capture.json').read_text());altered=original|dict(fixture=False);(prepared/'capture.json').write_text(json.dumps(altered))
  wrong=json.loads(binding.read_text())|dict(build='other');binding.write_text(json.dumps(wrong))
  reject('compiler-destination-mismatch',lambda:run(prepared,a.producer,binding,a.out/'forbidden'))
  original_code=(prepared/'code.bin').read_bytes();(prepared/'code.bin').write_bytes(b'tampered')
  reject('prepared-input-tamper',lambda:run(prepared,a.producer,binding,a.out/'forbidden'))
  (prepared/'code.bin').write_bytes(original_code);(prepared/'capture.json').write_text(json.dumps(original))
  actual_destination=original|dict(fixture=False,build=real['build'],cache_identity=real['cache'])
  (prepared/'capture.json').write_text(json.dumps(actual_destination));binding.write_text(json.dumps(dict(build=real['build'],cache_identity=real['cache'],producer_sha256=hashlib.sha256(a.producer.read_bytes()).hexdigest())))
  reject('83-compiler-cannot-target-89',lambda:run(prepared,a.producer,binding,a.out/'forbidden'))
  (prepared/'capture.json').write_text(json.dumps(original))
  require_count=15
  if len(rejects)!=require_count:raise RuntimeError(rejects)
  result=dict(status='PASS',loaded='synthetic code, profile shape and effective returns from one capture',rejects=rejects,physical_capture=False,variant_generated=False,GPU_validated=False,target89_build=real['build'],source=source)
  (a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
