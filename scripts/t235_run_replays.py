#!/usr/bin/env python3
"""Require repeatable same-binary controls, then compare two runs per native-package case."""
import argparse,hashlib,json,os,re,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for key in ['executable','manifest','output','repeatability']:p.add_argument('--'+key,type=Path,required=True)
p.add_argument('--target',default='0x56420000');a=p.parse_args();root=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();exe=a.executable.resolve();exe_sha=sha(exe);proof=json.loads(a.repeatability.read_text())
if proof.get('status')!='repeatable' or proof.get('exe_sha256')!=exe_sha:
 sys.exit('T235 refused: repeatable controls of this exact binary are required; no replay started')
configuration=proof['selected_configuration'];controls=[x for x in proof['runs'] if x['name'].startswith(configuration+'-')]
assert len(controls)==2 and controls[0]['images'][0]['sha256']==controls[1]['images'][0]['sha256']
reference=controls[0]['images'][0]['sha256'];a.output.mkdir(parents=True,exist_ok=False)
env=os.environ.copy()
for key in list(env):
 if key.startswith(('ME1_','T8_','T235_','T413_','LP_','VK_')) or key=='LD_PRELOAD':env.pop(key)
env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_FPS_HUD='0')
receipt={'executable':str(exe),'executable_sha256':exe_sha,'repeatability_proof':str(a.repeatability.resolve()),'proof_sha256':sha(a.repeatability),'manifest_sha256':sha(a.manifest),'configuration':configuration,'reference_scope':'Two fresh controls of this binary and configuration; historic controls excluded','runs':[]}
def save():(a.output/'comparison.json').write_text(json.dumps(receipt,indent=2)+'\n')
for case in ['baseline','hit','reject']:
 for repeat in [1,2]:
  name=case+'-'+str(repeat);d=a.output/name;d.mkdir();(d/'userdata').mkdir();cache=d/'cache'
  e=dict(env,ME1_T8_CACHE_DIR=str(cache),XDG_DATA_HOME=str(d/'userdata'))
  if case!='baseline':e['ME1_T8_SHADER_PACKAGE']=str(a.output/('package-valid' if case=='hit' else 'package-reject'))
  cmd=['xvfb-run','-a']+(['setarch','x86_64','-R'] if configuration=='aslr-off' else [])+[str(exe),str(a.manifest),a.target]
  with (d/'run.log').open('w') as log:result=subprocess.run(cmd,cwd=d,env=e,stdout=log,stderr=log,timeout=180)
  assert result.returncode==0 and sha(exe)==exe_sha
  text=(d/'run.log').read_text(errors='replace');rgba=[{'path':str(f.resolve()),'width':1920,'height':1080,'bytes':f.stat().st_size,'sha256':sha(f)} for f in sorted(d.glob('*.rgba'))]
  assert len(rgba)==3 and all(f['bytes']==1920*1080*4 for f in rgba)
  row={'case':case,'repeat':repeat,'rgba':rgba,'translations':text.count('T235_TRANSLATE'),'exact_hits':text.count('T235_SPECIALIZATION exact_hit'),'package_rejections':re.findall(r'T235_PACKAGE rejected=([^ ]+)',text),'translate_ns':sum(map(int,re.findall(r'T235_TRANSLATE[^\n]*translate_ns=(\d+)',text))),'emit_ns':sum(map(int,re.findall(r'T235_TRANSLATE[^\n]*emit_ns=(\d+)',text)))};receipt['runs'].append(row);save()
  assert all(f['sha256']==reference for f in rgba),'Full RGBA equality failed; no tolerance or pixel exclusions'
  if case=='hit':assert row['translations']==0 and row['exact_hits']>0
  else:assert row['translations']==controls[0]['translations']>0
  if case=='reject':assert 'profile-capabilities' in row['package_rejections']
  if name=='baseline-1':
   profiles=list(cache.rglob('profile.bin'));assert len(profiles)==1;generation=profiles[0].parent
   subprocess.run([sys.executable,str(root/'scripts/t235_make_package.py'),str(generation),str(a.output/'package-valid')],check=True)
   mutated=a.output/'reject-generation';shutil.copytree(generation,mutated);f=mutated/'profile.bin';data=bytearray(f.read_bytes());data[-1]^=1;f.write_bytes(data)
   subprocess.run([sys.executable,str(root/'scripts/t235_make_package.py'),str(mutated),str(a.output/'package-reject')],check=True)
receipt['full_RGBA_repeatable_and_identical']=True;save();print('T235_NATIVE_REPEATABLE_RGBA_PASS')
