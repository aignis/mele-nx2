import os
from pathlib import Path
import subprocess,json,hashlib
W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=Path('/mnt/v/masseffect/me1-sw2/out')/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');T=Path('/tmp/me1-build/t1966')
cmd=['aarch64-linux-gnu-gcc','-static','-O1',str(W/'scripts/t1966/layout_test.c'),str(O/'lift_guest_arena.o'),'/mnt/v/masseffect/me1-sw2/out/t1931-thor133/objects/lift_heap_core.o','-o',str(T/'layout_test')]
subprocess.run(cmd,check=True);p=subprocess.run(['qemu-aarch64-static',str(T/'layout_test')],capture_output=True,text=True,timeout=30);(O/'layout-qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
(O/'layout-test.json').write_text(json.dumps(dict(status='PASS_QEMU_LAYOUT',command=cmd,result=p.stdout.strip(),coverage=['real arena provider mapping 4GiB','original retained core, exact 1GiB capacity','last heap byte writable','no room and UINT64_MAX rejected','free consistency','direct start and last arena byte sentinels preserved']),indent=2));print(p.stdout)
