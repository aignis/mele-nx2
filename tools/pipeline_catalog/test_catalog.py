import unittest,tempfile,json,struct
from pathlib import Path
from types import SimpleNamespace
from catalog import read,sha,materialize
class Integrity(unittest.TestCase):
 def test_bad_length(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x';p.write_bytes(b'a'*64+b'\0'*8+struct.pack('<Q',5)+b'xx')
   with self.assertRaises(ValueError):read(p)
 def test_materialize_and_tamper(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d);(r/'blobs').mkdir();p=r/'blob';p.write_bytes(b'a'*64+b'\0'*8+struct.pack('<Q',4)+b'test');h=sha(p);p.rename(r/'blobs'/h)
   import hashlib
   c={'identity':'a'*64,'files':{'test.key':{'sha256':h,'bytes':84,'payload_sha256':hashlib.sha256(b'test').hexdigest()}}};(r/'catalog.json').write_text(json.dumps(c));materialize(SimpleNamespace(catalog=r,out=r/'good'));self.assertEqual((r/'good/test.key').read_bytes(),(r/'blobs'/h).read_bytes());(r/'blobs'/h).write_bytes(b'changed')
   with self.assertRaises(ValueError):materialize(SimpleNamespace(catalog=r,out=r/'bad'))
if __name__=='__main__':unittest.main()
