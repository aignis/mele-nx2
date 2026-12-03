"""Reproduce directed capture/layout tests with ASan/UBSan. No device access."""
import hashlib,json,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2734');T=Path('/tmp/me1-build/t2734');T.mkdir(exist_ok=True,parents=True)
cc=['cc','-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-fsanitize=address,undefined','-g','-I'+str(R/'runtime/switch/source'),str(R/'tests/t2734/point.c'),str(R/'runtime/switch/source/lift_calibration.c'),'-o',str(T/'test')]
build=subprocess.run(cc,text=True,capture_output=True);(O/'test-build.log').write_text(build.stdout+build.stderr);assert build.returncode==0
p=subprocess.run([str(T/'test')],text=True,capture_output=True);(O/'test.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
j=dict(task='T2734',status='PASS_DIRECTED_ASAN_UBSAN',command=cc,log=str(O/'test.log'),log_sha256=hashlib.sha256((O/'test.log').read_bytes()).hexdigest(),sources={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [R/'tests/t2734/point.c',R/'runtime/switch/source/lift_calibration.c',R/'runtime/switch/source/lift_calibration.h']},limits=['Synthetic reader validates rejection behavior, not live Switch object layout. Static base/guest anchors are checked by layout.py; live metaclass/name checks remain mandatory at marker.'])
(O/'test-receipt.json').write_text(json.dumps(j,indent=2)+'\n');print(p.stdout)
