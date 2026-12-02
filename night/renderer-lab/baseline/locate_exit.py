from pathlib import Path
import subprocess,hashlib
A='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';R=Path('/mnt/v/masseffect/me1-sw2');data=subprocess.check_output([A,'p',str(R/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a'),'exit_hooks.cpp.o']);print('effective',hashlib.sha256(data).hexdigest())
for base in [R/'out/t1404-abort-chain',Path('/home/icasula/e2-t1404-merged')]:
 for p in base.glob('**/*exit*'):
  if p.is_file():print(str(p),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
