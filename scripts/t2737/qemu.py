"""Reuse directed PF/AF and precise fault banks in isolated persistent paths."""
from pathlib import Path
import subprocess,hashlib,json,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2737/qemu';O.mkdir(exist_ok=True)
rows=[]
for label,old in [('af','t2328-af-variant'),('fp','t2409-fp/qemu')]:
 src=R/'out'/old;d=O/label;d.mkdir(exist_ok=True);shutil.copyfile(src/'cases.json',d/'cases.json')
 for name in (['bank.py'] if label=='af' else ['bank.py','fault.py']):
  raw=(src/name).read_text();text=raw.replace('out/'+old,'out/t2737/qemu/'+label)
  import re
  text=re.sub(r'/tmp/me1-build/t[0-9]+(?:-bank|-qemu)', '/tmp/me1-build/t2737-qemu-'+label,text)
  p=d/name;p.write_text(text)
  with (d/(name+'.log')).open('w') as log:subprocess.run(['wsl','-d','Ubuntu','--','python3',p.as_posix().replace('V:/','/mnt/v/')],check=True,stdout=log,stderr=subprocess.STDOUT)
  rows.append(dict(bank=label,name=name,source_sha256=hashlib.sha256((src/name).read_bytes()).hexdigest(),output_sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
(O/'receipt.json').write_text(json.dumps(dict(status='PASS_REUSED_DIRECTED_BANKS',rows=rows,limits=['Directed PF/AF states and masked exceptions; no whole-game equivalence','Actual corpus port separately proves exact local block identity and isolated removals']),indent=2));print('PASS_QEMU')

