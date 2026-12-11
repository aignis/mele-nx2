"""Offline protection regression: current reference survives same-session archival."""
import runpy,tempfile,argparse
from pathlib import Path
ns=runpy.run_path('tools/sw2_ftp'); fn=ns['cmd_put']; g=fn.__globals__
class Fake:
 port=5000
 def __init__(self): self.moves=[]
 def __enter__(self): return self
 def __exit__(self,*a): pass
 def storbinary(self,*a,**k): pass
 def rename(self,a,b): self.moves.append((a,b))
f=Fake()
g.update(ftp_connect=lambda *a:f,mkdir_components=lambda *a:None,cwd_components=lambda *a:None,
 list_entries=lambda ftp,p: [] if p.endswith('/old') else ['133-savedata-names-ME1.nro','F4-ME1.nro','F4-22-ME1.nro','F3-AF-ME1.nro'],ftp_size=lambda *a:3)
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'nro';p.write_bytes(b'abc')
 args=argparse.Namespace(local=str(p),remote='/switch/F4-22-ME1.nro',host='fake',port=5000,timeout=1,archive_obsolete_me1=True,keep_nro=['F4-ME1.nro'],receipt=None)
 assert fn(args)==0
 assert f.moves==[('F3-AF-ME1.nro','/switch/old/F3-AF-ME1.nro')],f.moves
print('PASS preserve 133/current F4/candidate; obsolete control archived by rename')
