from pathlib import Path
import runpy,tempfile,json,hashlib,types,posixpath,ftplib
from unittest.mock import patch
W=Path(__file__).resolve().parents[2];m=types.ModuleType('ftp');m.__dict__.update(runpy.run_path(str(W/'tools/sw2_ftp')))
class FTP:
 port=5000
 def __init__(self,files,bad=False):self.files=files;self.cur='';self.uploads=[];self.bad=bad;self.closed=False
 def voidcmd(self,c):pass
 def storbinary(self,c,f,blocksize):
  self.files[self.cur+'/'+c[5:]]=f.read();self.uploads.append(self.cur+'/'+c[5:])
 def size(self,n):return len(self.files[self.cur+'/'+n])+(1 if self.bad and '.partial-priority-' in n else 0)
 def rename(self,a,b):self.files[self.cur+'/'+b]=self.files.pop(self.cur+'/'+a)
 def close(self):self.closed=True
root='/switch/me-nx-ru-t3022/game_root'
def case(kind):
 with tempfile.TemporaryDirectory(prefix='t3063-') as tmp:
  t=Path(tmp);src=t/'source';src.mkdir();prior=t/'prior';prior.mkdir();entries=[]
  for rel,data in [('FillerFiles/z.jnk',b'fill'),('Layer0/game',b'actual'),('default.xex',b'xex')]:
   p=src/rel;p.parent.mkdir(exist_ok=True);p.write_bytes(data);entries.append(dict(path=rel,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
  manifest=t/'files.json';manifest.write_text(json.dumps(entries))
  row=dict(index=0,path=entries[0]['path'],bytes=4,remote_size=4,local_sha256=entries[0]['sha256'])
  d=dict(manifest=str(manifest),manifest_sha256=m.sha256_file(manifest),source=str(src),nro_directory=root.rsplit('/',1)[0],game_data_directory=root,files_verified=1,bytes_verified=4)
  files={root+'/FillerFiles/z.jnk':b'fill'}
  if kind=='foreign':files[root+'/default.xex']=b'keep'
  if kind=='partial':files[root+'/default.xex']=b'o';d['current']=dict(path='default.xex',bytes=3,status='uploading',index=999)
  (prior/'receipt.json').write_text(json.dumps(d));(prior/'progress.jsonl').write_text(json.dumps(row)+'\n')
  ftp=FTP(files,kind=='badsize');out=t/'out'
  def cwd(f,d):f.cur=d
  def ls(f,d):return [posixpath.basename(x) for x in f.files if posixpath.dirname(x)==d]
  g=m.cmd_priority_tree.__globals__
  with patch.dict(g,ftp_connect=lambda *a:ftp,mkdir_components=cwd,cwd_components=cwd,list_entries=ls):
   rc=m.cmd_priority_tree(types.SimpleNamespace(previous=str(prior),output=str(out),host='fake',port=5000,timeout=1))
  r=json.loads((out/'receipt.json').read_text());assert ftp.closed
  if kind in ('foreign','badsize'):assert rc==3 and not r['complete']
  else:
   assert rc==0 and r['complete'] and r['files_verified']==3 and r['bytes_verified']==13
   assert 'default.xex.partial' in ftp.uploads[0] and 'Layer0/game.partial' in ftp.uploads[1]
   assert len(ftp.uploads)==2 and files[root+'/FillerFiles/z.jnk']==b'fill'
   if kind=='partial':assert any('.preserved-' in k and v==b'o' for k,v in files.items())
  if kind=='foreign':assert files[root+'/default.xex']==b'keep'
  if kind=='badsize':assert root+'/default.xex' not in files
for kind in ['normal','partial','foreign','badsize']:case(kind)
print('PASS route-based reordered checkpoint, filler last, own partial preserved, foreign preserved, SIZE failure uncredited')

