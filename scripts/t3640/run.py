import json,subprocess,shutil,hashlib,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(sys.argv[1] if len(sys.argv)>1 else '/home/icasula/me1-build/t3640-r1');W.mkdir(parents=True,exist_ok=False)
O=R/'out/t3640';O.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
obj=R/'out/t3637/libgcc/unwind-dw2.o';receipt=json.loads((R/'out/t3637/receipt.json').read_text());assert sha(obj)==receipt['libgcc']['object_sha256']
package=R/'out/t1417-unwinder-nosve/tests/t1417';suite=W/'tests';shutil.copytree(package,suite)
deb=next(Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot/debs').glob('libc++-19-dev_*_arm64.deb'))
private=W/'deps';subprocess.run(['dpkg-deb','-x',str(deb),str(private)],check=True)
lib=private/'usr/lib/llvm-19/lib/libc++experimental.a';assert lib.exists()
p=suite/'suite/run.py';raw=p.read_text();old="run(cmd,'build.log');prefix=";assert raw.count(old)==1
p.write_text(raw.replace(old,"cmd[1:1]=['-B/usr/aarch64-linux-gnu/lib','-L/usr/aarch64-linux-gnu/lib','-L"+str(lib.parent)+"'];run(cmd,'build.log');prefix="))
build=R/'out/t3637/libgcc'
cmd=['python3','-B',str(p),str(W/'qemu'),'--build',str(build)]
r=subprocess.run(cmd,capture_output=True,text=True);(O/'run.log').write_text(r.stdout+r.stderr)
if (W/'qemu').exists():shutil.copytree(W/'qemu',O/'qemu',dirs_exist_ok=True)
result=dict(status='PASS' if r.returncode==0 else 'BLOCKED',object_sha256=sha(obj),archive_sha256=sha(build/'libgcc.a'),historical_allocated_sections_equal=receipt['libgcc_historical_allocated_sections_equal'],command=cmd,dependency_deb=str(deb),dependency_deb_sha256=sha(deb),experimental_sha256=sha(lib),adaptation='Private extraction of existing ARM64 deb, explicit installed ARM64 CRT search directory; no installation or rebuild',suite_original_sha256=sha(package/'suite/run.py'),suite_adapted_sha256=sha(p),returncode=r.returncode)
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print(r.stdout+r.stderr);assert r.returncode==0


