"""Apply exactly the seven production T2472 hunks to the historical Thor adapter."""
from pathlib import Path
import subprocess,sys,re
W=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
base=subprocess.check_output(G+['show','67a98c2bf0ee30dc7306013f5b7f1731e0fac614:scripts/t2039/lift_threads.c']).decode()
diff=subprocess.check_output(G+['diff','8915d169^','8915d169','--unified=0','--','runtime/switch/source/lift_threads.c']).decode()
chunks=re.split(r'^@@.*@@.*\n',diff,flags=re.M)[1:];assert len(chunks)==7
for c in chunks:
 old=''.join(x[1:]+'\n' for x in c.splitlines() if x.startswith('-'))
 new=''.join(x[1:]+'\n' for x in c.splitlines() if x.startswith('+'))
 if not old:old='#define SEMA_MAX 512\n';new=old+new
 assert base.count(old)==1,(old,base.count(old));base=base.replace(old,new)
out.write_text(base)
