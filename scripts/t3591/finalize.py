"""T3591: add E1's error-only arbitration observer to exact corrected Blackbox; no compile/FTP."""
import copy,hashlib,json,os,re,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3591';B=Path('/mnt/v/masseffect/build/t3591')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(log,p.stderr[-1500:]);return p.stdout
hand=load(R/'out/t3567/handoff.json')
obj=R/'out/t3567/lift_mutex_failure.o';receipt=R/'out/t3567/lift_mutex_failure.o.receipt.json'
# Reuse E1 directed tests by exact artifact hashes; do not rerun them.
assert sha(R/'out/t3567/test.elf')==hand['test_elf_sha256']
assert (R/'out/t3567/qemu.log').read_text()==hand['qemu']
save(O/'directed-tests.json',dict(status='PASS_REUSED_NOT_RERUN',result=hand['qemu'],test_elf_sha256=hand['test_elf_sha256'],evidence=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in [R/'out/t3567/test.elf',R/'out/t3567/qemu.log',R/'out/t3567/handoff.json']],scope='Injected SVC errors; linked checks in interception.json; no PC graphics bank',performance_authorization='Team decision 883 requires this observer on every next-batch NRO; supersedes original exclusion from timing comparisons'))
files=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in sorted(O.iterdir())if p.is_file()]
files.extend(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in [obj,receipt,R/'out/t3567/handoff.json'])
save(O/'review-isa-inputs.json',dict(task='T3591',files=files,review='PENDING',ISA='PENDING',delivery_enabled=False,scope='Incremental error-only observer; verify real interception, Result preservation, original mutex abort and diagnostics bounds'))
