from pathlib import Path
import tempfile,runpy,types,json,posixpath,hashlib
from unittest.mock import patch
W=Path(__file__).resolve().parents[2];m=runpy.run_path(str(W/'tools/sw2_ftp'));g=m['cmd_control_profile'].__globals__
paths=['/me1/calibration.enable','/me1/autobench.cfg','/switch/me1-r0v3.cfg','/switch/me1-gpu-scale.cfg']
class FTP:
 port=5000
 def __init__(self,files):self.files=dict(files);self.closed=0;self.moves=[]
 def rename(self,a,b):assert b not in self.files;self.files[b]=self.files.pop(a);self.moves.append((a,b))
 def close(self):self.closed+=1
for kind in ['absent','present','collision','changed']:
 with tempfile.TemporaryDirectory(prefix='t3078-') as tmp:
  t=Path(tmp);original={paths[i]:v for i,v in enumerate([b'cal\n',b'auto\n',b'3\n',b'1\n'])} if kind!='absent' else {}
  ftp=FTP(original)
  if kind=='collision':ftp.files[paths[0]+'.saved-T3078-original']=b'keep'
  def ls(f,d):return [posixpath.basename(p) for p in f.files if posixpath.dirname(p)==d]
  def read(f,path,local,expected):
   data=f.files[path];digest=hashlib.sha256(data).hexdigest();assert len(data)==expected['bytes']
   if expected.get('sha256'):assert digest==expected['sha256']
   Path(local).write_bytes(data);return dict(complete=True,verified=True,bytes=len(data),sha256=digest,local=str(local))
  with patch.dict(g,ftp_connect=lambda *a:ftp,list_entries=ls,ftp_size=lambda f,p:len(f.files[p]),download_file=read):
   rc=m['cmd_control_profile'](types.SimpleNamespace(output=str(t/'activation'),restore=None,host='fake',port=5000,timeout=1))
   if kind=='collision':assert rc==3 and not ftp.moves and ftp.files[paths[0]]==original[paths[0]];continue
   assert rc==0 and all(p not in ftp.files for p in paths) and ftp.closed==1
   receipt=json.loads((t/'activation/receipt.json').read_text());assert receipt['control_and_F1_ready'] and receipt['ended']
   for path,data in original.items():assert ftp.files[path+'.saved-T3078-original']==data
   if kind=='changed':ftp.files[paths[2]]=b'user modification'
   before=dict(ftp.files);rc=m['cmd_control_profile'](types.SimpleNamespace(output=str(t/'restoration'),restore=str(t/'activation/receipt.json'),host='fake',port=5000,timeout=1))
   if kind=='changed':assert rc==3 and ftp.files==before
   else:assert rc==0 and ftp.files==original
print('PASS four absent, originals preserved+hash verified, exact restoration, collision refuses all mutation, changed live marker preserved, connection closed')
