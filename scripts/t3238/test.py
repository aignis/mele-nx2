import importlib.machinery,importlib.util,tempfile,hashlib,json
from pathlib import Path
from unittest.mock import patch
repo=Path(__file__).resolve().parents[2];loader=importlib.machinery.SourceFileLoader('ftp3238',str(repo/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
results=[]
for present in (False,True):
 for fail in (False,True):
  data={p:b'original' for p in m.OFF_PATHS} if present else {};original=dict(data);moves=[]
  class F:
   def rename(self,a,b):assert b not in data;data[b]=data.pop(a);moves.append((a,b))
   def storbinary(self,cmd,stream,blocksize):data[cmd[5:]]=stream.read()
  def listing(f,d):return [dict(name=p.rsplit('/',1)[1],bytes=len(v),directory=False) for p,v in data.items() if p.rsplit('/',1)[0]==d]
  def download(f,p,dest,expected):
   dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data[p]);h=hashlib.sha256(data[p]).hexdigest();return dict(complete=not (fail and 'originals' in str(dest)),verified=not (fail and 'originals' in str(dest)),bytes=len(data[p]),sha256=h,local=str(dest))
  with tempfile.TemporaryDirectory() as d,patch.object(m,'directory_entries',side_effect=listing),patch.object(m,'download_file',side_effect=download):
   r={}
   try:m.prepare_joint_profile(F(),Path(d)/'profile',r,lambda:None)
   except ValueError:assert present and fail and not moves and data==original
   else:
    assert r['capture_configuration']['complete'];assert data['/switch/me1-r0v3.cfg']==b'3\n';assert len(moves)==len(original)
  results.append(dict(present=present,readback_failure=fail,result='PASS'))
out=Path('out/t3238');out.mkdir(parents=True,exist_ok=True);(out/'test.json').write_text(json.dumps(results,indent=2));print('PASS profile backup/presence/readback cases')
