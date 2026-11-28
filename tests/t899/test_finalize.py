import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location("finalizer",Path(__file__).with_name("finalize.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Finalize(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.d=Path(self.tmp.name)
        (self.d/"snapshots").mkdir();(self.d/"qemu.log").write_text("test fixture only\n")
        self.rows=[dict(type="config",schema="t899-journal-v1"),
                   dict(type="seal",flips=150,checkpoints=2,events=0,files=0,bytes=0,inputs=0)]
    def tearDown(self):self.tmp.cleanup()
    def save(self): (self.d/"capture.journal").write_text("\n".join(map(json.dumps,self.rows))+"\n")
    def test_seal_manifest(self):
        self.save();m.finalize(self.d)
        result=json.loads((self.d/"capture.json").read_text())
        self.assertEqual(result["schema"],"t897-capture-v1")
    def test_missing_seal(self):
        self.rows.pop();self.save()
        with self.assertRaisesRegex(ValueError,"seal"):m.finalize(self.d)
    def test_rejected_producer(self):
        self.rows.insert(1,dict(type="reject",reason="unreadable"));self.save()
        with self.assertRaisesRegex(ValueError,"rejected"):m.finalize(self.d)
    def test_file_inventory(self):
        (self.d/"snapshots"/"extra").write_bytes(b"x");self.save()
        with self.assertRaisesRegex(ValueError,"inventory"):m.finalize(self.d)
    def test_short_snapshot(self):
        self.rows.insert(1,dict(type="event",kind="submit",seq=1,id=1,
          buffers=[dict(path="snapshots/one",size=4,stable=True,lane="DCB")]))
        self.rows[-1].update(events=1,files=1,bytes=4)
        (self.d/"snapshots"/"one").write_bytes(b"x");self.save()
        with self.assertRaisesRegex(ValueError,"size"):m.finalize(self.d)
if __name__=="__main__":unittest.main()
