from pathlib import Path
import subprocess,sys,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2766';G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
Path('/tmp/me1-build').mkdir(parents=True,exist_ok=True)
s=subprocess.check_output(G+['show','388cf1b0:scripts/t2763/test.py'],text=True);s=s.replace("['cc','-std=c11'","['aarch64-linux-gnu-gcc','-static','-std=c11'").replace("subprocess.run([str(b/'test')]","subprocess.run(['qemu-aarch64-static','-cpu','max',str(b/'test')]")
# Preserve exact generated wrapper and transformed test recipe as evidence.
(O/'indicator-qemu.py').write_text(s);p=subprocess.run(['python3',str(O/'indicator-qemu.py'),str(W),str(O/'indicator')],capture_output=True,text=True);(O/'indicator-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
q=R/'out/t2745/qemu/receipt.json';old=next(x for x in json.loads(q.read_text())if x['task']=='calibration');assert old['rc']==0
(O/'qemu.json').write_text(json.dumps(dict(task='T2766',status='PASS',indicator=dict(rc=p.returncode,stdout=p.stdout,recipe_sha256=hashlib.sha256(s.encode()).hexdigest(),scope='Actual visible HUD wrapper with hidden-HUD stub, AArch64 QEMU;8states64fields4gates/truncation. Not physical display.'),core_reused=old,producer_pin='388cf1b0',limits='Directed host emulation only; no physical scene/save readiness claim'),indent=2)+'\n');print(p.stdout)
