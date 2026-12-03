import importlib.machinery,importlib.util,tempfile,json
from pathlib import Path
from unittest.mock import patch
l=importlib.machinery.SourceFileLoader('ftp2676',str(Path(__file__).resolve().parents[2]/'tools/sw2_ftp'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
class FTP:
 def __init__(self):self.paths={'/switch/133-savedata-names-ME1.nro':1,'/switch/F4-V1-ME1.nro':10,'/switch/old/F4-R3-ME1.nro':20,'/switch/F4-22-ME1.nro':30};self.moves=[]
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def rename(self,a,b):assert b not in self.paths;self.paths[b]=self.paths.pop(a);self.moves.append((a,b))
with tempfile.TemporaryDirectory() as d:
 t=Path(d);spec=t/'batch.json';spec.write_text(json.dumps(dict(task='T2676',files=[dict(name='F4-V1-ME1.nro',bytes=10,sha256='a'*64),dict(name='F4-R3-ME1.nro',bytes=20,sha256='b'*64)])))
 args=m.build_parser().parse_args(['restore-nro-batch',str(spec),'--receipt',str(t/'receipt.json')])
 for bad in [True,False]:
  ftp=FTP()
  if bad:ftp.paths['/switch/old/F4-R3-ME1.nro']=21
  with patch.object(m,'ftp_connect',return_value=ftp) as connect,patch.object(m,'ftp_size',side_effect=lambda f,p:f.paths[p]),patch.object(m,'list_entries',side_effect=lambda f,p:[Path(k).name for k in f.paths if str(Path(k).parent).replace('\\','/')==p]):
   rc=m.cmd_restore_nro_batch(args);assert connect.call_count==1
   if bad:assert rc==3 and not ftp.moves
   else:
    assert rc==0 and len(ftp.moves)==2
    assert '/switch/F4-R3-ME1.nro' in ftp.paths and '/switch/F4-V1-ME1.nro' in ftp.paths and '/switch/133-savedata-names-ME1.nro' in ftp.paths
print('PASS single connection, preflight SIZE barrier, restore RNFR/RNTO, preserve reference/control, archive inactive; no RETR/STOR')
