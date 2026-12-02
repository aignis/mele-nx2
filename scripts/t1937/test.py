from pathlib import Path
import subprocess,json,sys,hashlib,importlib.util
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1937-thor-segv';T=Path('/tmp/me1-build/t1937');C=sys.argv[1]
spec=importlib.util.spec_from_file_location('receipt',T/'compile_with_receipt.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
src=W/'scripts/t1937/path_test.c';obj=T/'path_test.o';exe=T/'path_test';dep=obj.with_suffix('.d');header=W/'scripts/t1931/frozen/home/icasula/e2-t1178-hle-thor/runtime/switch/source/lift_diag.h'
cmd=['aarch64-linux-gnu-gcc','-O2','-ffunction-sections','-fdata-sections','-I'+str(header.parent),'-MMD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
rec,rc,out,err=w.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'path-test-receipt.json'),command=cmd,source_repo=str(R),source_commit=C,sources=[('scripts/t1937/path_test.c',str(src))],headers=[('scripts/t1937/platform.c',str(src.parent/'platform.c')),(str(header.relative_to(W)),str(header))],depfile=str(dep),depfile_repo_root=str(R));assert rc==0,err
for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
subprocess.run(['aarch64-linux-gnu-gcc','-static','-Wl,--gc-sections',str(obj),'-o',str(exe)],check=True)
p=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=10);assert p.returncode==0,(p.stdout,p.stderr)
(O/'path-test.json').write_text(json.dumps({'rc':p.returncode,'stdout':p.stdout,'stderr':p.stderr,'binary_sha256':hashlib.sha256(exe.read_bytes()).hexdigest()},indent=2)+'\n');print(p.stdout)
