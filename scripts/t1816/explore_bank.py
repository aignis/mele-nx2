from pathlib import Path
import subprocess,json
H=Path(__file__).resolve().parent;O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');B=Path('/tmp/me1-build/t1816');base=Path('/home/icasula/e1-t1446-terminal-runtime');sh=Path('/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c')
cmd=['aarch64-linux-gnu-gcc','-O2','-ffunction-sections','-fdata-sections','-DME1_HOST_BENCH','-I'+str(base/'runtime/bare'),'-I'+str(sh.parent),'-I/home/icasula/e1-t1472-runtime-diagnostic/runtime/switch/source','-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final','-c',str(sh),'-o',str(B/'shim-linux.o')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'shim-linux-build.log').write_text(p.stdout+p.stderr);print('BUILD',p.returncode,p.stderr[-3000:])
for src in [sh,base/'runtime/switch/source/lift_terminal_record.c']:
 s=src.read_text(); print(src.name);print('\n'.join(x for x in s.splitlines() if 'memcmp' in x or 'hle_dispatch_frame' in x or 'service_lock' in x)[:2100])
