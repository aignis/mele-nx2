import posixpath
import contextlib,hashlib,importlib.machinery,importlib.util,io,json,tempfile
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];loader=importlib.machinery.SourceFileLoader('ftp_test',str(R/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);t=importlib.util.module_from_spec(spec);loader.exec_module(t)
class Fake:
 port=5000
 def __init__(self,data):self.data=dict(data);self.mutations=[];self.directory="/"
 def path(self,p):return posixpath.normpath(posixpath.join(self.directory,p))
 def cwd(self,p):self.directory=self.path(p)
 def voidcmd(self,p):return '200'
 def size(self,p):return len(self.data[p])
 def retrbinary(self,cmd,cb,*args,**kw):cb(self.data[self.path(cmd.removeprefix('RETR '))])
 def rename(self,a,b):assert b not in self.data;self.data[b]=self.data.pop(a);self.mutations.append((a,b))
 def storbinary(self,cmd,stream,blocksize):p=cmd.removeprefix('STOR ');self.data[p]=stream.read();self.mutations.append(('STOR',p))
 def close(self):pass
def entries(f,d):return [dict(name=p.rsplit('/',1)[1],directory=False,bytes=len(v)) for p,v in f.data.items() if p.rsplit('/',1)[0]==d]
with tempfile.TemporaryDirectory() as temp,patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')):
 root=Path(temp);snap=root/'snapshot.json';snap.write_text(json.dumps(dict(configs=[dict(remote='/me1/overlay.cfg',exists=True,bytes=3,sha256=hashlib.sha256(b'old').hexdigest())])))
 for original_flags in ({},{'/switch/me1-drv0.cfg':b'old marker','/switch/me1-gpu-timestamp.cfg':b'', '/switch/me1-drv0-interactive.cfg':b'1\n'}):
  original=dict({'/me1/overlay.cfg':b'old','/me1/overlay.cfg.bak':b'backup'},**original_flags);f=Fake(original)
  act=root/('act'+str(len(original_flags)));res=root/('restore'+str(len(original_flags)))
  with patch.object(t,'ftp_connect',return_value=f),patch.object(t,'directory_entries',side_effect=entries):
   a=t.build_parser().parse_args(['probe-profile','--snapshot',str(snap),'--output',str(act)]);assert t.cmd_probe_profile(a)==0
   assert f.data['/switch/me1-drv0.cfg']==f.data['/switch/me1-gpu-timestamp.cfg']==b'1\n' and '/switch/me1-drv0-interactive.cfg' not in f.data
   a=t.build_parser().parse_args(['probe-profile','--restore',str(act/'receipt.json'),'--output',str(res)]);assert t.cmd_probe_profile(a)==0
   assert {p:v for p,v in f.data.items() if '.saved-' not in p}==original
 # Configuration drift must refuse all mutation.
 f=Fake({'/me1/overlay.cfg':b'BAD'})
 with patch.object(t,'ftp_connect',return_value=f),patch.object(t,'directory_entries',side_effect=entries),contextlib.redirect_stderr(io.StringIO()):
  a=t.build_parser().parse_args(['probe-profile','--snapshot',str(snap),'--output',str(root/'bad')]);assert t.cmd_probe_profile(a)==3 and not f.mutations
 print('PASS absent/present marker roundtrips preserve exact bytes/absence and unrelated overlay; drift refuses before mutation; sockets blocked')
with tempfile.TemporaryDirectory() as temp,patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')):
 root=Path(temp);snap=root/'snapshot.json';snap.write_text(json.dumps(dict(configs=[])))
 original={'/me1/calibration.enable':b'original flag','/me1/autobench.cfg':b'enabled=0\n','/switch/me1-drv0.cfg':b'1\n','/switch/me1-gpu-timestamp.cfg':b'1\n'};f=Fake(original)
 with patch.object(t,'ftp_connect',return_value=f),patch.object(t,'directory_entries',side_effect=entries):
  a=t.build_parser().parse_args(['probe-profile','--calibration','--snapshot',str(snap),'--output',str(root/'activate')]);assert t.cmd_probe_profile(a)==0
  assert f.data['/me1/calibration.enable']==b'T2717 CALIBRATION ONLY\n' and '/me1/autobench.cfg' not in f.data
  a=t.build_parser().parse_args(['probe-profile','--calibration','--restore',str(root/'activate/receipt.json'),'--output',str(root/'restore')]);assert t.cmd_probe_profile(a)==0
  assert {p:v for p,v in f.data.items() if '.saved-' not in p}==original
 print('PASS calibration exact opt-in; autobench quarantined even enabled=0; exact restore; independent probe flags unchanged')
with tempfile.TemporaryDirectory() as temp,patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')):
 root=Path(temp);snap=root/'snapshot.json';snap.write_text(json.dumps(dict(configs=[])))
 original={'/me1/calibration.enable':b'T2717 CALIBRATION ONLY\n','/switch/me1-drv0.cfg':b'1\n'};f=Fake(original)
 with patch.object(t,'ftp_connect',return_value=f),patch.object(t,'directory_entries',side_effect=entries):
  a=t.build_parser().parse_args(['probe-profile','--cp','--snapshot',str(snap),'--output',str(root/'activate')]);assert t.cmd_probe_profile(a)==0
  assert f.data['/switch/me1-r0v3.cfg']==b'1\n'
  a=t.build_parser().parse_args(['probe-profile','--cp','--restore',str(root/'activate/receipt.json'),'--output',str(root/'restore')]);assert t.cmd_probe_profile(a)==0
  assert {p:v for p,v in f.data.items() if '.saved-' not in p}==original
 print('PASS CP opt-in/restore mechanics; independent configs unchanged; not authorization for simultaneous activation')
