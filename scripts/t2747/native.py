"""Generate native semaphore-only candidate from exact retained historical source."""
from pathlib import Path
import subprocess,sys
W=Path(__file__).resolve().parents[2];G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];git=lambda *a:subprocess.check_output([*G,*a]);O=Path('/mnt/v/masseffect/me1-sw2/out/t2747');mode=sys.argv[1];commit=sys.argv[2]
data=git('show','67a98c2b:scripts/t2039/lift_threads.c');text=data.decode()
f=lambda s:s[s.index('#define SEMA_MAX'):s.index('/* Generic read-loop',s.index('#define SEMA_MAX'))]
base=git('show','3b45eac5:runtime/switch/source/lift_threads.c').decode();assert f(text)==f(base)
if mode=='candidate':
 new=git('show',commit+':runtime/switch/source/lift_threads.c').decode();text=text.replace(f(text),f(new),1).replace('static LiftCond thread_changed,sema_changed;','static LiftCond thread_changed;').replace('static int thread_cond_ready,sema_cond_ready;','static int thread_cond_ready;')
(O/(mode+'.c')).write_bytes(text.encode())
