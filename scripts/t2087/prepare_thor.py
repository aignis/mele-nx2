"""Prepare paired identical-image OFF/ON stationary Thor packages."""
from pathlib import Path
import json
import shutil
import subprocess

R=Path('V:/masseffect/me1-sw2')
base=R/'out/t2049-f1'
candidate=R/'out/t2087-light-bridge/thor'
m=json.loads((candidate/'manifest.json').read_text())
old=json.loads((R/'out/t2048-thor-f1/manifest.json').read_text())
m['replacements']=old['replacements']+m['replacements']
for setting in ['off','on']:
 name='t2087-thor-'+setting
 out=R/'out'/name
 assert not (out/'game-attempt.launched').exists()
 out.mkdir(exist_ok=True)
 for filename in ['save-inventory.json','heap-test.json','task-test.json']:
  shutil.copyfile(base/filename,out/filename)
 shutil.copytree(base/'seed',out/'seed',dirs_exist_ok=True)
 (out/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
 subprocess.run(['wsl','-d','Ubuntu','--','python3','/mnt/v/masseffect/wt-e1-plan-runtime/scripts/t2049/symbols_f1.py',name],check=True)
 print('PREPARED',name)
