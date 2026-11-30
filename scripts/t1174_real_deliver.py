from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[1];S=R/'out/t1174-real-gate';D=Path('/mnt/v/masseffect/me1-sw2/out/t1174-real-gate')
assert json.loads((S/'result.json').read_text())['status']=='PASS'
D.mkdir(exist_ok=False)
shutil.copytree(S,D,dirs_exist_ok=True)
for name in ['t1174_real_gate.py','t1174_real_elf.py','t1174_real_deliver.py']:shutil.copyfile(R/'scripts'/name,D/name)
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=dict(commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),files={str(p.relative_to(D)):dict(bytes=p.stat().st_size,sha256=h(p)) for p in D.rglob('*') if p.is_file()})
(D/'delivery.json').write_text(json.dumps(receipt,indent=2))
assert all(h(D/n)==v['sha256'] for n,v in receipt['files'].items())
print('PASS delivery',D,len(receipt['files']))
