from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2520-fixed720');O.mkdir(exist_ok=True)
s=(W/'scripts/t2510/test.py').read_text()
s=s.replace('out/t2510','out/t2520-fixed720/tests').replace('/tmp/me1-build/t2510','/tmp/me1-build/t2520/tests')
exec(compile(s,str(W/'scripts/t2510/test.py'),'exec'))
cmd[0]='aarch64-linux-gnu-gcc';cmd.insert(1,'-static');cmd[-1]=str(B/'bank-arm')
subprocess.run(cmd,check=True)
for mode,p in [('Original',primary),('fixed720',backup)]:
 shutil.copyfile(p,B/'sdmc:/me1/overlay.cfg')
 with (O/(mode+'-qemu.log')).open('w') as f:subprocess.run(['qemu-aarch64-static','-cpu','max',str(B/'bank-arm'),mode],check=True,cwd=B,stdout=f,stderr=subprocess.STDOUT)
(O/'qemu.json').write_text(json.dumps(dict(status='PASS_ARM_CONFIG_FIOS',binary_sha256=sha(B/'bank-arm'),limits='Platform stubs; no actual guest or GPU validation'),indent=2))
