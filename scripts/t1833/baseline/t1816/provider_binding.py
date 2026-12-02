from pathlib import Path
import json,subprocess,hashlib
r=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/I02-quota-native/frozen-inputs.json').read_text())
for x in r:
 if Path(x['path']).name in ['lift_terminal_record.o','lift_fast_libc.o','sw_trampoline.o']:
  print(Path(x['path']).name,x['path'],x['sha256']);s=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','--debug-dump=info',x['path']],text=True);print(s[:1500])
for p in ['/home/icasula/e2-t1173-hle-indexed/runtime/switch/source/lift_fast_libc.c','/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/sw_trampoline.S']:print(p,hashlib.sha256(Path(p).read_bytes()).hexdigest())
