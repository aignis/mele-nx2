#!/usr/bin/env python3
"""Real VMA image fragmentation/admission bank; no renderer or guest replay."""
from pathlib import Path
import json, subprocess, os, re
root=Path(__file__).resolve().parents[2]
out=root/'out/t718-exact';out.mkdir(parents=True,exist_ok=True)
up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
cmd=['c++','-std=c++20','-O2','-pthread','-I'+str(up/'externals/vma/include'),
     '-I'+str(up/'externals/vulkan-headers/include'),
     '-I'+str(root/'renderer/switch_videocore/diagnostics'),
     str(root/'tests/t718/exact_bank.cpp'),'-lvulkan','-o',str(out/'image-bank')]
with (out/'compile.log').open('w') as f: subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
rows=[]
for mode in ['exact_'+str(n)+'_'+kind+'_'+size for n in [32,64] for kind in ['safe','fragmented','protected'] for size in ['small','large']]:
 p=subprocess.run([str(out/'image-bank'),mode],env=env,capture_output=True,text=True,timeout=20)
 (out/(mode+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
 row=dict(re.findall(r"([a-z_]+)=([^ ]+)",p.stdout.strip()))
 rows.append(row)
(out/'bank.json').write_text(json.dumps({'status':'PASS','scope':'Real lavapipe VMA images, custom 8 MiB pools; unchanged T514/T249, 23756800 B margin; baseline is accounting-only, occupancy controlled, NOT run67 reconstruction; dedicated buffer requests test exact physical sizes, NOT unknown failed image descriptor','command':cmd,'runs':rows},indent=2)+chr(10))
print('PASS twelve exact-margin scenarios; '+str(out/'bank.json'))
