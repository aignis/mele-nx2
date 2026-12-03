"""Offline only: exact path trace and collect-all-before-archive ordering."""
import importlib.machinery,importlib.util,json,tempfile,hashlib,ftplib
from pathlib import Path
from unittest.mock import patch
W=Path(__file__).resolve().parents[2]
loader=importlib.machinery.SourceFileLoader('sw2_ftp',str(W/'tools/sw2_ftp'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class FTP:
 port=5000
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def putcmd(self,c):self.last=c
 def getresp(self):
  if self.last.startswith('SIZE /'):raise ftplib.error_perm('550 File unavailable')
  return '257 "/me1/runs/'+('a'*32)+'/r"' if self.last=='PWD' else '213 17' if self.last.startswith('SIZE ') else '250 OK'
 def cwd(self,p):self.putcmd('CWD '+p);return self.getresp()
 def pwd(self):self.putcmd('PWD');return self.getresp()
 def retrlines(self,c,cb):self.putcmd(c);self.getresp();cb('-rw-r--r-- 1 x x 17 Dec 03 17:00 session.partial');return '226 OK'
 def voidcmd(self,c):self.putcmd(c);return self.getresp()
 def size(self,p):self.putcmd('SIZE '+p);return int(self.getresp()[4:])
f=FTP();diag=m.diagnose_path(f,'/me1/runs/'+('a'*32)+'/r')
assert not diag['ready_to_collect']
assert next(x for x in diag['steps'] if x['operation'].startswith('SIZE relative'))['result']==17
assert diag['steps'][-1]['error']=='error_perm: 550 File unavailable'
assert [x['command'] for x in diag['trace'] if 'command' in x]==['CWD /','CWD me1','CWD runs','CWD '+('a'*32),'CWD r','PWD','LIST','TYPE I','SIZE session.partial','TYPE I','SIZE /me1/runs/'+('a'*32)+'/r/session.partial']
with tempfile.TemporaryDirectory() as td:
 root=Path(td);manifest=root/'batch.json';builds=[dict(label='flip',build='a'*32),dict(label='v1',build='b'*32),dict(label='r1',build='c'*32)]
 manifest.write_text(json.dumps(dict(diagnostic_run='/me1/runs/'+('a'*32)+'/r',builds=builds)))
 def args(out):return m.build_parser().parse_args(['collect-batch',str(manifest),'--output',str(root/out),'--finished'])
 with patch.object(m,'ftp_connect',return_value=FTP()) as connect,patch.object(m,'diagnose_path',return_value=dict(ready_to_collect=False)),patch.object(m,'cmd_get') as get,patch.object(m,'archive_run') as archive:
  assert m.cmd_collect_batch(args('blocked'))==3
  assert connect.call_count==1 and not get.called and not archive.called
 events=[]
 def collect(a,connection):
  events.append('get:'+a.build);p=Path(a.local_dir)/a.build/'r'/'session.partial';p.parent.mkdir(parents=True);p.write_text('build='+a.build+' run=r')
  remote='/me1/runs/'+a.build+'/r';row=dict(local=str(p),remote=remote+'/session.partial',bytes=p.stat().st_size,sha256=m.sha256_file(p),complete=True,verified=True)
  m.write_json(Path(a.local_dir)/'manifest.sha256.json',dict(files=[row],selections=[dict(remote=remote,selected=True)]));return 0
 def archive(ftp,remote):
  assert events.count('get:'+'a'*32)==events.count('get:'+'b'*32)==events.count('get:'+'c'*32)==1
  events.append('archive:'+remote);return remote.replace('/runs/','/runs-old/')
 with patch.object(m,'ftp_connect',return_value=FTP()) as connect,patch.object(m,'diagnose_path',return_value=dict(ready_to_collect=True)),patch.object(m,'cmd_get',side_effect=collect),patch.object(m,'verify_inventory'),patch.object(m,'archive_run',side_effect=archive):
  assert m.cmd_collect_batch(args('good'))==0 and connect.call_count==1
 assert len(events)==6 and all(x.startswith('get:') for x in events[:3])
 # A third-build failure must preserve both earlier collections without archiving.
 events.clear()
 def fail_third(a,connection):
  if a.build=='c'*32:raise OSError('simulated R1 transfer blocked')
  return collect(a,connection)
 with patch.object(m,'ftp_connect',return_value=FTP()),patch.object(m,'diagnose_path',return_value=dict(ready_to_collect=True)),patch.object(m,'cmd_get',side_effect=fail_third),patch.object(m,'verify_inventory'),patch.object(m,'archive_run') as archived:
  assert m.cmd_collect_batch(args('partial'))==3 and not archived.called
  partial=json.loads((root/'partial/receipt.json').read_text())
  assert partial['error']=='OSError: simulated R1 transfer blocked'
  assert len(partial['collections'])==2 and all(x['complete'] for x in partial['collections'])
 spec=json.loads(manifest.read_text());spec.pop('diagnostic_run');manifest.write_text(json.dumps(spec))
 with patch.object(m,'ftp_connect',return_value=FTP()) as connect,patch.object(m,'directory_entries',return_value=[dict(name='new',directory=True)]),patch.object(m,'diagnose_path',return_value=dict(ready_to_collect=False)) as diagnose,patch.object(m,'cmd_get') as get:
  assert m.cmd_collect_batch(args('discovered'))==3
  diagnose.assert_called_once();assert diagnose.call_args.args[1]=='/me1/runs/'+('a'*32)+'/new'
  assert not get.called and connect.call_count==1
print('PASS offline path trace, preserved 550, single connection, diagnostic stop, all three identities verified before archive')
