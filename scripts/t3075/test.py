from pathlib import Path
import runpy,types,tempfile,json,hashlib,posixpath
from unittest.mock import patch
W=Path(__file__).resolve().parents[2];m=runpy.run_path(str(W/'tools/sw2_ftp'))
class FTP:
 def __init__(self):self.cur='/';self.files={'/switch/F4-V1-T2592-ME1.nro':b'12345','/switch/133-base-ME1.nro':b'133','/switch/old-ME1.nro':b'old','/switch/old/old-ME1.nro':b'older'};self.closed=False;self.retr=0
 def cwd(self,path):self.cur=path
 def voidcmd(self,c):assert c=='TYPE I'
 def size(self,n):return len(self.files[n if n.startswith('/') else self.cur+'/'+n])
 def storbinary(self,c,f,blocksize):self.files[self.cur+'/'+c[5:]]=f.read()
 def rename(self,a,b):self.files[b if b.startswith('/') else self.cur+'/'+b]=self.files.pop(a if a.startswith('/') else self.cur+'/'+a)
 def close(self):self.closed=True
with tempfile.TemporaryDirectory(prefix='t3075-') as tmp:
 t=Path(tmp);(t/'control').write_bytes(b'12345');(t/'candidate').write_bytes(b'new')
 files=[dict(local='control',remote='/switch/F4-V1-T2592-ME1.nro',bytes=5,sha256=hashlib.sha256(b'12345').hexdigest(),verify_size_only=True),dict(local='candidate',remote='/switch/F1.nro',bytes=3,sha256=hashlib.sha256(b'new').hexdigest())]
 (t/'batch.json').write_text(json.dumps(dict(files=files,keep_me1_nro=['F4-V1-T2592-ME1.nro'],record_inventory=True)))
 ftp=FTP();g=m['cmd_put_batch'].__globals__
 def cwd(f,path):f.cur=path
 def ls(f,path):return [posixpath.basename(x) for x in f.files if posixpath.dirname(x)==path]
 with patch.dict(g,ftp_connect=lambda *a,**kw:ftp,mkdir_components=cwd,cwd_components=cwd,list_entries=ls):
  assert m['cmd_put_batch'](types.SimpleNamespace(manifest=str(t/'batch.json'),receipt=str(t/'receipt.json'),host='fake',port=5000,timeout=1,attempts=1,verify_remote_sha256=False))==0
 r=json.loads((t/'receipt.json').read_text());assert ftp.closed and r['complete'] and r['files'][0]['status']=='existing_size_verified' and r['files'][1]['published_size']==3
 assert ftp.files['/switch/F4-V1-T2592-ME1.nro']==b'12345' and ftp.files['/switch/133-base-ME1.nro']==b'133'
 assert ftp.files['/switch/old/old-ME1.nro']==b'older' and any(k.startswith('/switch/old/T3075-') and v==b'old' for k,v in ftp.files.items())
 assert r['inventory']['/switch'] and r['retired_nro'][0]['status']=='archived'
print('PASS SIZE-only existing control, final published SIZE, one closed connection, reference/guide retained, collision-safe RNFR/RNTO archival and inventory')
