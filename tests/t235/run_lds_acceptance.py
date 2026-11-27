"""Repeat diagnostic controls/hits/rejections and compare per-operation evidence."""
from pathlib import Path
import os,sys,subprocess,hashlib,json,re
r=Path(__file__).resolve().parents[2];exe=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=False)
manifest=Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();binary=sha(exe)
env=os.environ.copy()
for k in list(env):
 if k.startswith(('ME1_','T8_','T235_','T413_','LP_','VK_')) or k=='LD_PRELOAD':env.pop(k)
env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_FPS_HUD='0')
receipt={'exe':str(exe),'exe_sha256':binary,'manifest':str(manifest),'manifest_sha256':sha(manifest),'base':'3f2590bd + T235/T588','configuration':{k:v for k,v in env.items() if k.startswith(('VK_','LP_','SDL_','ME1_'))},'purpose':'T603 uniform LDS barrier exact acceptance; no per-operation GPU readbacks','input_scope':'Actual SPIR-V passed to vkCreateShaderModule; native specialization; all hardware registers; GCN, userdata, flattened userdata and SRT; bounded CPU guest-backing resource hashes. GPU-only or GPU-modified cached contents are not read back.','runs':[]}
def save():(out/'result.json').write_text(json.dumps(receipt,indent=2)+'\n')
for case in ['baseline','hit','reject']:
 for repeat in [1,2]:
  name=case+'-'+str(repeat);d=out/name;d.mkdir();(d/'userdata').mkdir()
  e=dict(env,ME1_T8_CACHE_DIR=str(d/'cache'),XDG_DATA_HOME=str(d/'userdata'),T235_TRACE_DIR=str(d/'trace'))
  if case!='baseline':e['ME1_T8_SHADER_PACKAGE']=str(out/('package-valid' if case=='hit' else 'package-reject'))
  command=['xvfb-run','-a',str(exe),str(manifest),'0x56420000']
  with (d/'run.log').open('w') as log:p=subprocess.run(command,cwd=d,env=e,stdout=log,stderr=log,timeout=240)
  assert p.returncode==0 and sha(exe)==binary
  text=(d/'run.log').read_text(errors='replace');images=[{'path':str(p),'width':1920,'height':1080,'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(d.glob('*.rgba'))];assert len(images)==3 and all(p['bytes']==1920*1080*4 for p in images)
  lines=[l for l in text.splitlines() if l.startswith('T235_TRACE_')]
  (d/'trace.log').write_text('\n'.join(lines)+'\n')
  receipt['runs'].append({'name':name,'case':case,'repeat':repeat,'translations':text.count('T235_TRANSLATE'),'exact_hits':text.count('T235_SPECIALIZATION exact_hit'),'images':images,'trace_path':str(d/'trace.log'),'trace_records':len(lines),'unavailable_cpu_inputs':text.count('complete=0'),'saturated':'T235_TRACE_SATURATED' in text});save();print(name,receipt['runs'][-1]['translations'],images[0]['sha256'],len(lines),flush=True)
  if name=='baseline-2':
   for filename in ['present-0.rgba','present-1.rgba','present-2.rgba']:
    assert (out/'baseline-1'/filename).read_bytes()==(d/filename).read_bytes(),'control-control differs; stop before hit/reject'
  if name=='baseline-1':
   gen=next((d/'cache').rglob('profile.bin')).parent
   subprocess.run(['python3',str(r/'scripts/t235_make_package.py'),str(gen),str(out/'package-valid')],check=True)
   import shutil;bad=out/'reject-generation';shutil.copytree(gen,bad);f=bad/'profile.bin';data=bytearray(f.read_bytes());data[-1]^=1;f.write_bytes(data)
   subprocess.run(['python3',str(r/'scripts/t235_make_package.py'),str(bad),str(out/'package-reject')],check=True)
for row in receipt['runs']:
 for filename in ['present-0.rgba','present-1.rgba','present-2.rgba']:
  assert (out/'baseline-1'/filename).read_bytes()==(out/row['name']/filename).read_bytes(),'exact RGBA FAIL '+row['name']
# Compare records by op/stage/kind/index, retaining first differing records and artifacts.
def records(name):
 result={}
 for line in (out/name/'trace.log').read_text().splitlines():
  fields=dict(re.findall(r'(\w+)=([^ ]+)',line));key=(line.split()[0],fields.get('op',''),fields.get('stage',''),fields.get('kind',''),fields.get('index',''))
  assert key not in result,key
  result[key]=fields
 return result
base=records('baseline-1');comparison=[]
for row in receipt['runs'][1:]:
 other=records(row['name']);diff=[]
 for key in base.keys()|other.keys():
  left=base.get(key);right=other.get(key)
  if left!=right:diff.append({'key':key,'baseline':left,'other':right})
 comparison.append({'case':row['name'],'different_records':len(diff),'first_differences':sorted(diff,key=lambda x:str(x['key']))[:30],'keys_equal':base.keys()==other.keys()})
receipt['trace_comparison']=comparison;save();print([(x['case'],x['different_records']) for x in comparison],flush=True)
