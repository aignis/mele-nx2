"""No ADB subprocesses: synthetic transport for negative startup/transfer cases."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from collections import namedtuple
spec=importlib.util.spec_from_file_location('thor',Path(__file__).with_name('thor.py'));t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
GOOD='HOST_LINK_OK\nHOST_ARENA_MAP rc=0 size=x\nHOST_IMAGE_LOAD bytes=41426944\n'
class FakeADB:
 def __init__(self,devices='List of devices attached\nTHOR device product:thor\n',free=10**12,opens=None,rc=0,timeout=False,bad_hash=False):
  self.devices=devices;self.free=free;self.opens=opens or [];self.rc=rc;self.timeout=timeout;self.bad_hash=bad_hash;self.serial=None;self.hashes={};self.pushes=[]
 def call(self,args,**kw):assert args==['devices','-l'];return self.devices
 def shell(self,s,**kw):
  if s.startswith('uname'):return 'aarch64\n4096\nMemTotal: 1\ncpuset: test'
  if s=='getconf PAGESIZE':return '4096'
  if s.startswith('df '):return 'Filesystem 1K-blocks Used Available Use% Mounted on\nx 9999999 0 '+str(self.free//1024)+' 0% /data'
  if s.startswith('sha256sum '):
   import shlex
   path=shlex.split(s)[1];h=self.hashes.get(path)
   return (('0'*64 if self.bad_hash else h)+'  '+path) if h else ''
  return ''
 def push(self,local,remote):self.pushes.append(remote);self.hashes[remote]=t.sha(local)
 def pull(self,remote,local):
  local.mkdir();(local/'startup.log').write_text(GOOD);(local/'returncode').write_text(str(self.rc));(local/'opens.log').write_text('\n'.join(self.opens))
  if self.timeout:(local/'timedout').write_text('timeout')
class Tests(unittest.TestCase):
 def test_no_device(self):
  with self.assertRaises(ValueError):t.select_device('List of devices attached\n')
 def test_unauthorized(self):
  with self.assertRaises(ValueError):t.select_device('List of devices attached\nX unauthorized\n')
 def test_multiple(self):
  with self.assertRaises(ValueError):t.select_device('List of devices attached\nX device\nY device\n')
 def test_single_authorized(self):self.assertEqual(t.select_device('List of devices attached\nX unauthorized\nY device product:test\n'),'Y')
 def test_empty_dump(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):t.manifest(Path(d))
 def test_cached_manifest_empty_source(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):t.validate_sources(dict(root=d,files=[dict(relative='missing',size=1)]))
 def test_bad_hash(self):
  with self.assertRaises(ValueError):t.checked_hash('b'*64,'a'*64)
 def test_markers_without_open(self):self.assertNotEqual(t.assess(GOOD,0,False,[],['/game/real'],True)['status'],'STARTUP_GAME_ACCESS_PASS')
 def test_unverified_open(self):self.assertNotEqual(t.assess(GOOD,0,False,['/game/real'],['/game/real'],False)['status'],'STARTUP_GAME_ACCESS_PASS')
 def test_open_wrong_file(self):self.assertNotEqual(t.assess(GOOD,0,False,['/game/empty'],['/game/real'],True)['status'],'STARTUP_GAME_ACCESS_PASS')
 def test_positive(self):self.assertEqual(t.assess(GOOD,0,False,['/game/real'],['/game/real'],True)['status'],'STARTUP_GAME_ACCESS_PASS')
 def test_signal_vs_timeout(self):
  signal=t.assess(GOOD,137,False,['/game/real'],['/game/real'],True);timeout=t.assess(GOOD,137,True,['/game/real'],['/game/real'],True)
  self.assertEqual(signal['termination'],'signal_or_high_exit:137');self.assertEqual(signal['signal_candidate'],9);self.assertEqual(timeout['termination'],'timeout');self.assertNotIn('PASS',signal['status']);self.assertNotIn('PASS',timeout['status'])
 def fixture(self,d):
  root=Path(d);(root/'original').write_bytes(b'actual game bytes');out=root/'out';out.mkdir()
  m=dict(root=str(root),files=[dict(relative='original',size=17,sha256=t.sha(root/'original'))]);t.save(out/'manifest.json',m)
  c=dict(env={'ME1_GAME_ROOT':'/bank/game'},remote_root='/bank',remote_binary='/bank/elf',seconds=1)
  return root,out,m,c,dict(assets=[],environment={'ME1_GAME_ROOT':'/bank/game'})
 def test_insufficient_space_no_push(self):
  with tempfile.TemporaryDirectory() as d:
   root,out,m,c,plan=self.fixture(d);fake=FakeADB(free=0)
   with self.assertRaises(ValueError):t.execute(fake,c,plan,m,out)
   self.assertFalse(fake.pushes)
 def test_bad_transfer_hash_cleanup(self):
  with tempfile.TemporaryDirectory() as d:
   root,out,m,c,plan=self.fixture(d);x=dict(local=str(root/'original'),remote='/bank/game/original',**{k:m['files'][0][k] for k in ['size','sha256']})
   with patch.object(t.shutil,'disk_usage',return_value=namedtuple('Usage','total used free')(10**12,0,10**12)):
    with self.assertRaises(ValueError):t.transfer_one(FakeADB(bad_hash=True),x,out/'stage')
   self.assertFalse((out/'stage/payload').exists());self.assertEqual((root/'original').read_bytes(),b'actual game bytes')
 def test_end_to_end_markers_no_open(self):
  with tempfile.TemporaryDirectory() as d:
   root,out,m,c,plan=self.fixture(d)
   with patch.object(t.shutil,'disk_usage',return_value=namedtuple('Usage','total used free')(10**12,0,10**12)):
    result=t.execute(FakeADB(),c,plan,m,out)
   self.assertNotIn('PASS',result['status']);self.assertFalse((out/'stage/payload').exists())
 def test_end_to_end_positive(self):
  with tempfile.TemporaryDirectory() as d:
   root,out,m,c,plan=self.fixture(d)
   with patch.object(t.shutil,'disk_usage',return_value=namedtuple('Usage','total used free')(10**12,0,10**12)):
    result=t.execute(FakeADB(opens=['/bank/game/original']),c,plan,m,out)
   self.assertEqual(result['status'],'STARTUP_GAME_ACCESS_PASS')
if __name__=='__main__':unittest.main()
