#!/usr/bin/env python3
"""Real VMA image fragmentation/admission bank; no renderer or guest replay."""
from pathlib import Path
import json, subprocess, os, re
root=Path(__file__).resolve().parents[2]
out=root/'out/t718';out.mkdir(parents=True,exist_ok=True)
up=Path('/home/icasula/e3-t5-f952-20261123/upstream')
cmd=['c++','-std=c++20','-O2','-pthread','-I'+str(up/'externals/vma/include'),
     '-I'+str(up/'externals/vulkan-headers/include'),
     '-I'+str(root/'renderer/switch_videocore/diagnostics'),
     str(root/'tests/t718/image_bank.cpp'),'-lvulkan','-o',str(out/'image-bank')]
with (out/'compile.log').open('w') as f: subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
rows=[]
for mode in ['batch64','all_eligible','pinned','blocked','callback','young','empty_retained','protected','bounds','wide']:
 p=subprocess.run([str(out/'image-bank'),mode],env=env,capture_output=True,text=True,timeout=20)
 (out/(mode+'.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
 row=dict(re.findall(r"([a-z_]+)=([^ ]+)",p.stdout.strip()))
 rows.append(row)
(out/'bank.json').write_text(json.dumps({'status':'PASS','scope':'Real lavapipe VMA images, custom 8 MiB pools; production T514 cap and T249 retry; controlled completion, no guest or console validation','command':cmd,'runs':rows},indent=2)+chr(10))
print('PASS ten image recovery scenarios; '+str(out/'bank.json'))
