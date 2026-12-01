"""Pure mocked checks: never invokes WSL, diskpart, mount or mkfs."""
import ast, base64, copy, json, types, unittest
from pathlib import Path
from unittest.mock import Mock
SOURCE = Path(__file__).with_name('disk.py').read_text()
compile(SOURCE, 'disk.py', 'exec')
tree = ast.parse(SOURCE)
functions = ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('need','candidate')], type_ignores=[])

class Selection(unittest.TestCase):
    def setUp(self):
        self.old = {'name':'/dev/sda','type':'disk','size':999,'maj:min':'8:0'}
        self.new = {'name':'/dev/sdz','type':'disk','size':149999845376,'maj:min':'8:240','fstype':None,'mountpoint':None}
        self.after = [self.old, self.new]
        self.signatures = []
        self.ns = {'json':json,'base64':base64,'SIZE':149999845376,
                   'disks':lambda:self.after,'os':types.SimpleNamespace(path=types.SimpleNamespace(basename=lambda x:x.split('/')[-1]), listdir=lambda x:[]),
                   'sp':types.SimpleNamespace(DEVNULL=-1,run=lambda *a,**k:types.SimpleNamespace(returncode=1)),
                   'run':lambda *a:json.dumps({'signatures':self.signatures})}
        exec(compile(functions,'functions','exec'),self.ns)
        self.before=base64.b64encode(json.dumps([self.old]).encode()).decode()
    def select(self): return self.ns['candidate'](self.before)
    def test_exact_empty_new_disk(self): self.assertEqual(self.select()['device'],'/dev/sdz')
    def test_wrong_size(self):
        self.new['size']+=1
        with self.assertRaises(SystemExit): self.select()
    def test_signature(self):
        self.signatures.append({'type':'ext4'})
        with self.assertRaises(SystemExit): self.select()
    def test_partition(self):
        self.new['children']=[{}]
        with self.assertRaises(SystemExit): self.select()
    def test_mounted(self):
        self.new['mountpoint']='/other'
        with self.assertRaises(SystemExit): self.select()
    def test_ambiguous(self):
        self.after.append(dict(self.new,name='/dev/sdy'))
        with self.assertRaises(SystemExit): self.select()
    def test_no_new_device(self):
        self.after=[self.old]
        with self.assertRaises(SystemExit): self.select()
    def test_existing_device_changed(self):
        self.after=[dict(self.old,size=1000), self.new]
        with self.assertRaises(SystemExit): self.select()
if __name__=='__main__': unittest.main()
