import importlib.machinery, importlib.util, json, tempfile, hashlib
from pathlib import Path
from unittest.mock import patch
p=Path(__file__).resolve().parents[2]/'tools/sw2_ftp'
l=importlib.machinery.SourceFileLoader('ftp',str(p));spec=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(spec);l.exec_module(m)
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);nro=t/'p.nro';nro.write_bytes(b'probe')
 manifest={'nros':[{'local':str(nro),'remote':'/switch/p.nro','bytes':5,'sha256':hashlib.sha256(b'probe').hexdigest()}],'configs':[{'remote':'/switch/active.cfg','bytes':2,'sha256':hashlib.sha256(b'1\n').hexdigest()}],'absent':['/switch/saved.cfg']}
 mp=t/'manifest.json';mp.write_text(json.dumps(manifest))
 for mode in ['ok','config_failure','size_failure']:
  class Fake:
   port=5000
   def __init__(self): self.moves=[];self.files={'/switch/old/p.nro':5,'/switch/active.cfg':2}
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def rename(self,a,b):assert b not in self.files;self.files[b]=self.files.pop(a);self.moves.append((a,b))
  f=Fake()
  def listing(ftp,d):return [dict(name=Path(k).name,bytes=v,directory=False) for k,v in f.files.items() if str(Path(k).parent).replace('\\','/')==d]
  with patch.object(m,'ftp_connect',return_value=f) as connect,patch.object(m,'directory_entries',side_effect=listing),patch.object(m,'download_file',return_value={'complete':mode!='config_failure','verified':mode!='config_failure'}),patch.object(m,'ftp_size',side_effect=lambda ftp,p:f.files[p]+int(mode=='size_failure')):
   args=m.build_parser().parse_args(['stage-session',str(mp),'--output',str(t/mode)])
   result=m.cmd_stage_session(args)
   assert connect.call_count==1
   assert result==(0 if mode=='ok' else 3)
   assert len(f.moves)==(1 if mode=='ok' else 0)
print('PASS stage-session: one connection, archived source recovered; config/SIZE failures prevent moves')
