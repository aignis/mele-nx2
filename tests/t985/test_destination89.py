"""Destination binding negatives. Synthetic loading is not a real variant."""
from pathlib import Path
import argparse,copy,json,os,shutil,subprocess
from capture_input import sha
from run_capture import run

def main():
 p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--prepared-fixture',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 driver=a.build/'driver/producer';binding=json.loads((a.build/'compiler-binding.json').read_text());prepared=a.out/'prepared';shutil.copytree(a.prepared_fixture,prepared)
 original=json.loads((prepared/'capture.json').read_text());rejects=[]
 def reject(label,fn):
  try:fn()
  except (ValueError,AssertionError,OSError,subprocess.CalledProcessError):rejects.append(label)
  else:raise RuntimeError('accepted negative '+label)
 def write(c,b):
  (prepared/'capture.json').write_text(json.dumps(c));(a.out/'binding.json').write_text(json.dumps(b))
 def invoke():run(prepared,driver,a.out/'binding.json',a.out/'forbidden-generation')
 env=dict(os.environ,XDG_DATA_HOME=str(a.out))
 with (a.out/'load.log').open('w') as log:subprocess.run([str(driver),'--coherent-check',str(prepared),'unused'],check=True,stdout=log,stderr=log,env=env)
 write(original,binding);reject('fixture-prohibited',invoke)
 c=original|dict(fixture=False,build=binding['build'],cache_identity=binding['cache_identity'],delivery_sha256=binding['delivery_sha256'])
 for key in ['build','cache_identity','delivery_sha256','serializer_version','serializer_sha256','profile_layout_sha256','source_manifest_sha256','producer_sha256']:
  bad=copy.deepcopy(binding);bad[key]='incompatible';write(c,bad);reject('binding-'+key,invoke)
 for key in ['build','cache_identity','delivery_sha256','serializer_version','profile_sha256']:
  bad=copy.deepcopy(c);bad[key]='incompatible';write(bad,binding);reject('capture-'+key,invoke)
 profile=prepared/'profile.raw';raw=profile.read_bytes()
 # Even changing the prepared hashes cannot replace the profile of the closed capture.
 data=bytes([1])+raw[1:];profile.write_bytes(data);bad=copy.deepcopy(c);bad['files']['profile.raw']['sha256']=sha(profile);bad['profile_sha256']=sha(profile);write(bad,binding)
 reject('profile-replacement-requires-original-closed-capture',invoke);profile.write_bytes(raw)
 write(c,binding)
 for label,data in [('profile-size',raw[:-1]),('profile-bool-encoding',raw[:20]+bytes([2])+raw[21:])]:
  profile.write_bytes(data)
  with (a.out/(label+'.log')).open('w') as log:
   reject(label,lambda:subprocess.run([str(driver),'--coherent-check',str(prepared),'unused'],check=True,stdout=log,stderr=log,env=env))
 profile.write_bytes(raw)
 reject('legacy-unbound-CLI',lambda:subprocess.run([str(driver),'profile83','meta83','code83','out83'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,env=env))
 assert not (a.out/'forbidden-generation').exists()
 (a.out/'result.json').write_text(json.dumps(dict(status='PASS',rejects=rejects,synthetic_load=True,real_profile=False,physical_capture=False,variant_generated=False,GPU_validated=False),indent=2)+'\n')
 print('PASS',len(rejects),'destination/profile rejects; synthetic load only')
if __name__=='__main__':main()
