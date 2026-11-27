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
    def test_linux_full_mode_rejected_before_staging(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            job=m.Job();root=Path(folder)
            with self.assertRaisesRegex(m.Blocked,'Linux no soportada'):job.prepare(root/'dump',root/'result')
            self.assertEqual(list(root.iterdir()),[])
    def test_bad_configuration(self):
        with tempfile.TemporaryDirectory() as folder:
            file=Path(folder)/'profile.json';file.write_text('{}')
            with self.assertRaises(m.Blocked):m.load_profile(file)
    def test_reject_launcher_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'canonical.elf').write_bytes(b'launcher')
            with self.assertRaises(prepare_sd_native.Blocked):prepare_sd_native.identify(m.Job(),Path(folder))
    def test_receipt_tamper(self):
        with tempfile.TemporaryDirectory(dir='/home/icasula') as folder:
            f=Path(folder)/'receipt.json';f.write_text('{}')
            with self.assertRaises(m.Blocked):m.Job().validate_resources(str(f))

if __name__=='__main__':unittest.main()
