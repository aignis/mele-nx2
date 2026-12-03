"""Prepare immutable save gates and symbol addresses for the AF Thor ELF."""
from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path('V:/masseffect/me1-sw2/out');O=R/'t2328-af-variant';C=R/'t2310-f3-thor2';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'thor-manifest.json').read_text());f=Path(m['binary']['path'].replace('/mnt/v/','V:/'));assert sha(f)==m['binary']['sha256']
base=json.loads((C/'thor-manifest.json').read_text());a={x['path']:x['sha256'] for x in m['retained_inputs'] if not x['corpus']};b={x['path']:x['sha256'] for x in base['retained_inputs'] if not x['corpus']};assert a==b and len(a)==46
for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(C/n,O/n)
lines=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',m['binary']['path']],text=True).splitlines()
symbols={x.split()[-1]:int(x.split()[0],16) for x in lines if len(x.split())==3}
(O/'symbols.json').write_text(json.dumps({k:symbols[k] for k in ['g_threads','vo_flips']},indent=2)+'\n')
(O/'thor-control.json').write_text(json.dumps(dict(control_ELF=base['binary'],candidate_ELF=m['binary'],runtime_inputs_identical=46,control_save_inventory_sha256=sha(C/'save-inventory.json'),candidate_save_inventory_sha256=sha(O/'save-inventory.json'),protocol='ExistingT2310:typedNormandy,30s stabilization,3x60s,cpu-clock99Hz byTID,top20,controlledSIGINT'),indent=2)+'\n')
print('THOR_READY46_RUNTIME_INPUTS_IDENTICAL',flush=True)
