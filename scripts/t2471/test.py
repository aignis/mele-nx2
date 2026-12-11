"""Offline checks for same-session project archive after SIZE; no network."""
from pathlib import Path
import importlib.machinery,importlib.util,tempfile,types,json
from unittest.mock import patch
p=Path(__file__).resolve().parents[2]/'tools/sw2_ftp'
loader=importlib.machinery.SourceFileLoader('ftp_tool',str(p));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class FTP:
 port=5000
 def __init__(self):self.moves=[];self.uploads=0
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def storbinary(self,cmd,f,blocksize):assert f.read()==b'abc';self.uploads+=1
 def rename(self,a,b):self.moves.append((a,b))
with tempfile.TemporaryDirectory() as d:
 root=Path(d);binary=root/'F4-ME1.nro';binary.write_bytes(b'abc');ftp=FTP();calls=[]
 args=types.SimpleNamespace(local=str(binary),remote='/switch/F4-ME1.nro',host='test',port=5000,timeout=1,archive_obsolete_me1=True,receipt=str(root/'receipt.json'))
 def connect(*a):calls.append(a);return ftp
 def listing(f,path):return ['133-savedata-names-ME1.nro','F3-AF-ME1.nro','F4-ME1.nro','F2a-21-22-ME1.nro','brewstore.nro'] if path=='/switch' else ['F2a-21-22-ME1.nro']
 with patch.object(m,'ftp_connect',connect),patch.object(m,'mkdir_components'),patch.object(m,'cwd_components'),patch.object(m,'list_entries',listing),patch.object(m,'ftp_size',return_value=3):
  assert m.cmd_put(args)==0
 assert len(calls)==1 and ftp.uploads==1 and len(ftp.moves)==1
 assert ftp.moves[0][0]=='F2a-21-22-ME1.nro' and ftp.moves[0][1].startswith('/switch/old/T2471-')
 receipt=json.loads((root/'receipt.json').read_text());assert receipt['verification'] and receipt['remote_size']==3 and receipt['inventory']
 ftp.moves=[]
 with patch.object(m,'ftp_connect',connect),patch.object(m,'mkdir_components'),patch.object(m,'ftp_size',return_value=2):
  try:m.cmd_put(args)
  except ValueError as e:assert 'SIZE mismatch' in str(e)
  else:raise AssertionError('archive permitted after mismatch')
 assert not ftp.moves
print('PASS one connection, SIZE gate, 133/control/candidate/unrelated preservation, rename-only collision handling and inventory receipt')
