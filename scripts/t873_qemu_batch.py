from pathlib import Path
import subprocess
for c in ['77b','80b']:
 r=Path(f'/home/icasula/e2-t{c}-nro');o=r/f'out/t{c}'
 with (o/'qemu-driver.log').open('w') as f:subprocess.run(['python3',str(r/'tests/t344_nro33/qemu_first_flips.py'),'--build',str(o/'qemu-build/build.json'),'--out',str(o/'qemu-full'),'--variant',c,'--seeds','101','--cpus','0,1','--budget','150','--stall','120','--native-threads'],stdout=f,stderr=subprocess.STDOUT,check=True)
 print(c,'QEMU_PASS',flush=True)
