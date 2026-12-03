"""Offline regression: choose only newest build by boot timestamp; reject ties/empty."""
import runpy
from pathlib import Path
m=runpy.run_path(str(Path(__file__).resolve().parents[2]/'tools/sw2_ftp'))
f=m['select_latest_build']
def entry(t,r):return dict(ranks=[(t,r)],selected=[r])
a=entry(20,'0000');b=entry(10,'ffff')
assert f(dict(v1=a,t2592=b))[:3]==(20,'v1','0000')
assert f(dict(t2592=b))[:3]==(10,'t2592','ffff')
for spec in ({},dict(v1=a,t2592=entry(20,'ffff'))):
 try:f(spec)
 except ValueError:pass
 else:raise AssertionError('Expected rejection')
print('PASS latest across builds: boot timestamp, single available, empty and tie rejection')
