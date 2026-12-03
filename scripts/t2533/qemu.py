"""ARM-only configuration bank; no repeat of the approved host tests."""
from pathlib import Path
import subprocess,json,hashlib,shutil
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2533-fixed720/tests');O.mkdir(exist_ok=True)
s=(W/'scripts/t2510/test.py').read_text().split('subprocess.run(cmd,check=True)')[0]
s=s.replace("out/t2510'","out/t2533-fixed720/tests'").replace('/tmp/me1-build/t2510','/tmp/me1-build/t2533/tests')
exec(compile(s,str(W/'scripts/t2510/test.py'),'exec'))
cmd[0]='aarch64-linux-gnu-gcc';cmd.insert(1,'-static');cmd[-1]=str(B/'bank-arm')
subprocess.run(cmd,check=True)
for mode,p in [('Original',primary),('fixed720',backup)]:
 cfg=B/'sdmc:/me1/overlay.cfg';cfg.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,cfg)
 with (O/(mode+'-qemu.log')).open('w') as f:subprocess.run(['qemu-aarch64-static','-cpu','max',str(B/'bank-arm'),mode],check=True,cwd=B,stdout=f,stderr=subprocess.STDOUT)
for mode,value in [('Original',0),('fixed720',1)]: (O/(mode+'.cfg')).write_text(f'hud=1\napm=0\nfps=60\nrefresh_ms=1000\nresolution={value}\n')
(O/'qemu.json').write_text(json.dumps(dict(status='PASS_ARM_CONFIG_FIOS',binary_sha256=sha(B/'bank-arm'),command=cmd,limits='Platform stubs, synthetic fixture; no guest/GPU or physical dimension validation; host tests not repeated'),indent=2))
print('QEMU_PASS')
