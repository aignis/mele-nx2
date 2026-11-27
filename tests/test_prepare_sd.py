import importlib.util
from pathlib import Path
import tempfile
import threading
import time
import unittest
import sys
sys.path.insert(0,str(Path(__file__).parents[1]/'tools'))
import prepare_sd_native
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('prepare_sd',Path(__file__).parents[1]/'tools/prepare_sd.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PreparerTests(unittest.TestCase):
    def test_reject_external_paths(self):
        for path in ['/tmp/test', '/', '//server/share']:
            with self.assertRaises(m.Blocked):m.linux_path(path)
    def test_cancel_before_any_write(self):
        job=m.Job();job.cancel.set()
        with self.assertRaises(m.Cancelled):job.prepare('/invalid','/invalid')
    def test_missing_dump(self):
        with self.assertRaises(m.Blocked):m.Job().prepare('/home/icasula/no-such-dump','/home/icasula/new-package')
    def test_copy_hash_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/'a';b=Path(folder)/'b';a.write_bytes(b'test'*10000)
            job=m.Job();self.assertEqual(job.copy(a,b),job.digest(a))
            with self.assertRaises(FileExistsError):job.copy(a,b)
    def test_copy_cancel(self):
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/'a';a.write_bytes(b'test');job=m.Job();job.cancel.set()
            with self.assertRaises(m.Cancelled):job.copy(a,Path(folder)/'b')
    def test_failed_stage(self):
        with tempfile.TemporaryDirectory() as folder:
            job=m.Job(lambda _:None);job.stage=Path(folder)
            with self.assertRaises(m.Blocked):job.run([sys.executable,'-c','raise SystemExit(9)'],folder)
    def test_cancel_process_group(self):
        with tempfile.TemporaryDirectory() as folder:
            job=m.Job(lambda _:None);job.stage=Path(folder)
            timer=threading.Timer(.3,job.cancel.set);timer.start();start=time.monotonic()
            with self.assertRaises(m.Cancelled):job.run([sys.executable,'-c','import time;time.sleep(30)'],folder)
            timer.join();self.assertLess(time.monotonic()-start,5)
    def test_dependency_failure_records_blocked(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            root=Path(folder);dump=root/'dump';(dump/'ME1').mkdir(parents=True)
            (dump/'ME1/LTCG-BioGame.elf').write_bytes(b'bad');(dump/'ME1/a').write_bytes(b'data')
            job=m.Job(lambda _:None)
            with self.assertRaises(m.Blocked):job.prepare(dump,root/'result',go='missing-go-t583')
            self.assertFalse((root/'result').exists())
            import json
            self.assertEqual(json.loads((job.stage/'provenance.json').read_text())['status'],'blocked')
            self.assertEqual((dump/'ME1/a').read_bytes(),b'data')
    def test_space_failure(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            root=Path(folder);dump=root/'dump';(dump/'ME1').mkdir(parents=True)
            (dump/'ME1/LTCG-BioGame.elf').write_bytes(b'bad');(dump/'ME1/a').write_bytes(b'data')
            with patch.object(m.shutil,'disk_usage',return_value=type('Disk',(),{'free':0})()):
                with self.assertRaisesRegex(m.Blocked,'Espacio'):m.Job(lambda _:None).prepare(dump,root/'result')
    def test_existing_destination_preserved(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            root=Path(folder);dump=root/'dump';(dump/'ME1').mkdir(parents=True)
            dst=root/'result';dst.mkdir();(dst/'marker').write_text('preserved')
            with self.assertRaises(m.Blocked):m.Job().prepare(dump,dst)
            self.assertEqual((dst/'marker').read_text(),'preserved')
    def test_stage_cancellation_records_cancelled(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            root=Path(folder);dump=root/'dump';(dump/'ME1').mkdir(parents=True)
            (dump/'ME1/LTCG-BioGame.elf').write_bytes(b'bad');(dump/'ME1/a').write_bytes(b'data')
            job=m.Job(lambda line:job.cancel.set())
            with self.assertRaises(m.Cancelled):job.prepare(dump,root/'result')
            import json
            self.assertEqual(json.loads((job.stage/'provenance.json').read_text())['status'],'cancelled')
            self.assertFalse((root/'result').exists())
    def test_reject_launcher_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'canonical.elf').write_bytes(b'launcher')
            with self.assertRaises(prepare_sd_native.Blocked):prepare_sd_native.identify(m.Job(),Path(folder))
    def test_receipt_tamper(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            f=Path(folder)/'receipt.json';f.write_text('{}')
            with self.assertRaises(m.Blocked):m.Job().validate_resources(str(f))

if __name__=='__main__':unittest.main()
