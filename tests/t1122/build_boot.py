# Compile the modified boot unit with the exact production configuration flags.
from pathlib import Path
import argparse,json,subprocess,hashlib
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--build',required=True);a=p.parse_args();B=Path(a.build).resolve()
ref=Path('/mnt/v/masseffect/me1-sw2/out/t1100/link-command.json');cmd=json.loads(ref.read_text())['recompiled'][0]
cmd=[x.replace('/home/icasula/e2-t1100-overlay/runtime/switch/source',str(R/'runtime/switch/source')).replace('/home/icasula/e2-t1100-overlay/runtime/bare',str(R/'runtime/bare')) for x in cmd]
cmd[cmd.index('-c')+1]=str(R/'runtime/switch/source/runtime_lift.c');cmd[cmd.index('-o')+1]=str(B/'switch/runtime_lift.o');cmd[cmd.index('-MF')+1]=str(B/'runtime_lift.d')
with (B/'boot-build.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
(B/'boot-build.json').write_text(json.dumps(dict(reference_sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),command=cmd,sha256=hashlib.sha256((B/'switch/runtime_lift.o').read_bytes()).hexdigest(),scope='Compile check with NRO91 production flags. E2 must compile this boot unit with destination NRO flags.'),indent=2));print('BOOT BUILD PASS')
