#!/usr/bin/env python3
import argparse,json,subprocess,os,re,hashlib,time
from pathlib import Path
from catalog import sha
p=argparse.ArgumentParser()
for n in ['catalog','replay','manifest','out']:p.add_argument('--'+n,type=Path,required=True)
p.add_argument('--target',default='0x56420000');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
c=json.loads((a.catalog/'catalog.json').read_text());rows=[]
for warm in [False,True]:
 d=a.out/('warm' if warm else 'cold');d.mkdir();cache=d/'cache';userdata=d/'userdata';userdata.mkdir()
 if warm:
  relative=Path('CUSA19500')/c['identity']/c['source_profile_directory']/c['source_generation']
  subprocess.run(['python3',str(Path(__file__).with_name('catalog.py')),'materialize','--catalog',str(a.catalog),'--out',str(cache/relative)],check=True)
 env=dict(os.environ,ME1_T8_CACHE_DIR=str(cache),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(userdata))
 t=time.monotonic()
 with (d/'run.log').open('w') as f:proc=subprocess.run(['xvfb-run','-a',str(a.replay),str(a.manifest),a.target],cwd=d,env=env,stdout=f,stderr=f,timeout=240)
 assert proc.returncode==0
 text=(d/'run.log').read_text(errors='replace');pre=re.search(r'Preloaded (\d+) pipelines',text);assert pre
 row={'warm':warm,'preloaded':int(pre[1]),'shader_compiles':len(re.findall(r'Compiling (?:cs|vs|fs|gs|hs|ds) shader',text)),'graphics_compiles':text.count('Compiling graphics pipeline'),'compute_compiles':text.count('Compiling compute pipeline'),'rgba_sha256':sha(d/'present-0.rgba'),'wall_s':time.monotonic()-t,'log_sha256':sha(d/'run.log')}
 if warm:
  assert row['preloaded']==len(c['recipes']) and not row['shader_compiles'] and not row['graphics_compiles'] and not row['compute_compiles']
  assert pre.start()<text.index('T8B_ABI submit_gfx')
 rows.append(row);print(json.dumps(row),flush=True)
assert rows[0]['rgba_sha256']==rows[1]['rgba_sha256']
result={'status':'PASS','replay_sha256':sha(a.replay),'manifest_sha256':sha(a.manifest),'catalog_sha256':sha(a.catalog/'catalog.json'),'before_first_submit':True,'full_rgba_equal':True,'runs':rows}
(a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
