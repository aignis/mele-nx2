import os,signal
from pathlib import Path
needle=b'/out/night-20261201/renderer-diagnostics/'
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  c=p.read_bytes();pid=int(p.parent.name)
  if pid!=os.getpid() and needle in c and any(x in c for x in [b'scripts/build.py',b'cc1plus',b'aarch64-none-elf-g++']):
   os.kill(pid,signal.SIGTERM);print('Stopped superseded T1743 process',pid)
 except (ProcessLookupError,PermissionError,FileNotFoundError):pass
