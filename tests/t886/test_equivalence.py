import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location("eq",Path(__file__).with_name("equivalence.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Equivalence(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.a=self.root/"a";self.b=self.root/"b"
        self.make(self.a,11,100,300,1)
        self.make(self.b,22,120,399,999)
    def tearDown(self): self.tmp.cleanup()
    def make(self,path,tid,start,end,fast):
        path.mkdir()
        log=(f"T84_ROLE tid={tid} role=guest slot=-1\n"
             f"T886_MAIN_PROGRESS tid={tid} slot=-1 flip=30 blocks={start} checkpoint=scene_30\n"
             f"T886_MAIN_PROGRESS tid={tid} slot=-1 flip=150 blocks={end} checkpoint=scene_150\n")
        (path/"qemu.log").write_text(log)
        data=(Path(__file__).parents[1]/"t886_signature/corpus/submit_000_0_dcb.pm4").read_bytes()
        (path/"dcb").write_bytes(data);(path/"ccb").write_bytes(b"")
        def buf(file,lane):
            data=(path/file).read_bytes()
            return dict(path=file,size=len(data),sha256=m.digest(data),stable=True,lane=lane)
        events=[dict(seq=1,kind="submit",id=1,name="sceGnmSubmitCommandBuffers",result=0,
                     buffers=[buf("dcb","DCB"),buf("ccb","CCB")])]
        events.append(dict(seq=2,kind="input",name="scePadRead",result=0,
                           request=buf("ccb","CCB"),response=buf("dcb","DCB")))
        events += [dict(seq=i+2,kind="flip",id=i,result=0) for i in range(1,151)]
        obj=dict(schema="t897-capture-v1",log_sha256=m.digest(log.encode()),complete=True,
                 input_calls_observed=1,events=events,
                 diagnostics=dict(FAST_HLE=fast,retries=fast))
        (path/"capture.json").write_text(json.dumps(obj))
    def change(self,fn):
        p=self.b/"capture.json";obj=json.loads(p.read_text());fn(obj);p.write_text(json.dumps(obj))
    def report(self): return m.compare(self.a,self.b)
    def test_globals_retries_and_block_counts_are_diagnostic(self):
        self.assertEqual(self.report()["status"],"MATCHED_OBSERVED_SCOPE")
        self.assertEqual(self.report()["cpu_work_equivalence"],"not_certified")
    def test_result_and_order_mismatch(self):
        self.change(lambda o:o["events"][0].update(result=7))
        self.assertEqual(self.report()["status"],"MISMATCH")
    def test_changed_valid_command_bytes(self):
        data=bytearray((self.b/"dcb").read_bytes())
        result=m.signature([[dict(lane="DCB",size=len(data),data=bytes(data))]])
        item=next(x for x in result["submits"][0][0]["packets"] if x.get("opcode")==0x10)
        data[item["offset"]+4]^=1
        (self.b/"changed_dcb").write_bytes(data)
        self.change(lambda o:o["events"][0]["buffers"][0].update(path="changed_dcb",sha256=m.digest(data)))
        self.assertEqual(self.report()["status"],"MISMATCH")
    def test_input_result_changed(self):
        self.change(lambda o:o["events"][1].update(result=1))
        self.assertEqual(self.report()["status"],"MISMATCH")
    def test_input_coverage_missing(self):
        self.change(lambda o:o.pop("input_calls_observed"))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_missing_lane(self):
        self.change(lambda o:o["events"][0]["buffers"].pop())
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_gap(self):
        self.change(lambda o:o["events"][0].update(seq=9))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_unstable(self):
        self.change(lambda o:o["events"][0]["buffers"][0].update(stable=False))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_changed_content(self):
        p=self.b/"dcb";data=bytearray(p.read_bytes());data[-1]^=1;p.write_bytes(data)
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_path_escape(self):
        self.change(lambda o:o["events"][0]["buffers"][0].update(path="../outside"))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_bound(self):
        self.change(lambda o:o["events"][0]["buffers"][0].update(size=m.MAX_BUFFER+4))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_slot15_cannot_supply_main_progress(self):
        p=self.b/"qemu.log";text=p.read_text().replace("PROGRESS tid=22 slot=-1","PROGRESS tid=33 slot=15")
        p.write_text(text);self.change(lambda o:o.update(log_sha256=m.digest(text.encode())))
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_legacy_without_manifest(self):
        (self.b/"capture.json").unlink()
        self.assertEqual(self.report()["status"],"BLOCKED_CAPTURE")
    def test_checkpoint_not_equal(self):
        p=self.b/"qemu.log";text=p.read_text().replace("scene_150","different")
        p.write_text(text);self.change(lambda o:o.update(log_sha256=m.digest(text.encode())))
        self.assertEqual(self.report()["status"],"MISMATCH")
if __name__=="__main__":unittest.main()
