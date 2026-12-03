"""Prepare eligible control and test real FTP client with synthetic transport; no network."""
import hashlib,importlib.machinery,importlib.util,json,contextlib,io
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2749')
loader=importlib.machinery.SourceFileLoader('delivery_ftp',str(R/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);ftp=importlib.util.module_from_spec(spec);loader.exec_module(ftp)
base=json.loads(Path('V:/masseffect/me1-sw2/out/t2739/upload.json').read_text())
base['files'][0]['verify_only']=True
base['archive_nro']=['F4-V1-T2592-T2698-ME1.nro']
(O/'upload.json').write_text(json.dumps(base,indent=2)+'\n')
class Fake:
 def __init__(self,data):self.data=data;self.moves=[]
 def voidcmd(self,p):return "200"
 def size(self,p):return len(self.data[p])
 def retrbinary(self,cmd,cb):cb(self.data[cmd.removeprefix('RETR ')])
 def rename(self,a,b):assert b not in self.data;self.data[b]=self.data.pop(a);self.moves.append((a,b))
 def close(self):pass
raw=b'test bytes\x00\xff';sha=hashlib.sha256(raw).hexdigest();checks=[]
with patch('socket.socket',side_effect=AssertionError('NETWORK_FORBIDDEN')):
 assert ftp.verify_remote_sha256(Fake({'/test':raw}),'/test',len(raw),sha)['verified']
 for content,count in ((raw,len(raw)+1),(raw[:-1]+b'x',len(raw))):
  try:ftp.verify_remote_sha256(Fake({'/test':content}),'/test',count,sha)
  except ValueError:pass
  else:raise AssertionError('corruption accepted')
 checks.append('SHA256 stream: exact PASS, SIZE and same-size corruption refused')
 small=O/'synthetic-input';small.write_bytes(raw)
 m=O/'synthetic.json';m.write_text(json.dumps(dict(files=[dict(local=str(small),remote='/switch/control-ME1.nro',sha256=sha,bytes=len(raw),verify_only=True)],archive_nro=['obsolete-ME1.nro'])))
 args=ftp.build_parser().parse_args(['put-batch',str(m),'--receipt',str(O/'synthetic-receipt.json'),'--verify-remote-sha256'])
 def inv(f,d):return [p.rsplit('/',1)[1] for p in f.data if p.rsplit('/',1)[0]==d]
 for collision in (False,True):
  f=Fake({'/switch/control-ME1.nro':raw,'/switch/obsolete-ME1.nro':b'old'})
  if collision:f.data['/switch/old/obsolete-ME1.nro']=b'existing'
  with patch.object(ftp,'ftp_connect',return_value=f) as connect,patch.object(ftp,'list_entries',side_effect=inv),contextlib.redirect_stderr(io.StringIO()):
   rc=ftp.cmd_put_batch(args);assert connect.call_count==1
  assert rc==(3 if collision else 0)
  assert len(f.moves)==(0 if collision else 1)
 checks.append('verify-only + archive one connection; occupied archive refused without RNFR')
(O/'local-checks.json').write_text(json.dumps(dict(checks=checks,remote_modified=False,connections=0),indent=2)+'\n')
print('PASS',checks)
# Refresh pending candidates locally; never infer approval from filenames or hashes.
session_path=O/'session.json'
if session_path.exists():
 session=json.loads(session_path.read_text(encoding='utf-8'))
 pending=[]
 for slot,folder in [('DRV0 T2715','t2715'),('timestamps T2731','t2731')]:
  root=O.parent/'t2745'/folder;vp=root/'verification.json'
  verification=json.loads(vp.read_text()) if vp.exists() else {}
  artifacts=verification.get('artifacts',{})
  nro=next((dict(path=str(root/name),**meta) for name,meta in artifacts.items() if name.endswith('.nro')),None)
  pending.append(dict(candidate=slot,artifact=nro,evidence=str(vp),reported_status=verification.get('status','NOT_DELIVERED'),
   blocked=['QEMU PASS not delivered','unique review PASS not delivered','ISA PASS not delivered','E2 final approval/receipt not delivered'],eligible=False))
 for slot,folder in [('calibration T2734','calibration'),('CP capture T2736','cp')]:
  root=O.parent/'t2745'/folder
  pending.append(dict(candidate=slot,evidence=str(root),eligible=False,blocked=['Approved final NRO with local hash/size not delivered','QEMU/check_nro/unique review/ISA complete receipts not delivered']))
 session.update(followup_task='T2750',pending_candidates=pending,deadline='2026-12-04T07:00:00+01:00',
  policy='Wait for E2 delivery; upload each independently approved candidate without waiting for optional slots. Never reverify control or open an empty FTP connection. Keep configurations unchanged until complete restoration recipe and live revalidation. Pending data is informational, not an upload approval.')
 session_path.write_text(json.dumps(session,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
