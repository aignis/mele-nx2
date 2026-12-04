"""Run T3015 fixed cases on AArch64 QEMU; reuse producer sanitizer evidence."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3024');T=Path('/tmp/me1-build/t3024');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
producer=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t3015/results.json').read_text())
assert sha(O/'source/lift_calibration.c')==json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t3015/switch-compile-receipt.json').read_text())['files'][0]['sha256']
cmd=['aarch64-linux-gnu-gcc','-static','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-Wno-unused-function','-I'+str(W/'runtime/switch/source'),str(W/'tests/t3015/walk.c'),str(O/'source/lift_calibration.c'),'-o',str(T/'walk')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'qemu-build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
run=['qemu-aarch64-static','-cpu','max',str(T/'walk')];p=subprocess.run(run,capture_output=True,text=True);(O/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
assert 'FIXED full point reads=1992' in p.stdout and 'PASS uncached metadata pressure' in p.stdout
(O/'qemu.json').write_text(json.dumps(dict(task='T3024',status='PASS',compile=cmd,run=run,stdout=p.stdout,test_sha256=sha(W/'tests/t3015/walk.c'),reused_producer=producer,limits='Synthetic core on AArch64 QEMU; no physical scene readiness or saved-transform equivalence'),indent=2)+'\n');print(p.stdout)

