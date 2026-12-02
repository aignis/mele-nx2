from pathlib import Path
import subprocess,re,json
O=Path(__file__).resolve().parent;E=O/'async-evidence';repo='/home/icasula/e1-spin-fastpath/src';commit='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
for path in ['runtime/switch/source/sw_libc_shims125.c','runtime/switch/Makefile.runtime-lift']:
 p=subprocess.run(['git','-C',repo,'show',commit+':'+path],capture_output=True);(E/Path(path).name).write_bytes(p.stdout)
 a=p.stdout.decode().splitlines();hits=[i for i,l in enumerate(a) if re.search(r'sigaction|_shim_signal|pf_bridge|profiler|sw_threads_asm|threads.S',l)]
 for i in hits[:14]:print(path,i+1,'\n'.join(a[max(i-2,0):i+4]))
