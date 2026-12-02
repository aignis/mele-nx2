from pathlib import Path
import subprocess,importlib.util,json,hashlib
p=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.s')
print('\n'.join(p.read_text().splitlines()[:35]))
for t in ['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-as','/usr/bin/aarch64-linux-gnu-as','/usr/bin/aarch64-linux-gnu-objdump']:
 print(t,subprocess.check_output([t,'--version']).decode().splitlines()[0])
print('capstone',importlib.util.find_spec('capstone'))
print('source bytes',p.stat().st_size)
for p in Path('/mnt/c/Users/halco/AppData/Local/Packages').glob('*Ubuntu*/LocalState/*.vhdx'): print('vhdx',str(p),p.stat().st_size)
