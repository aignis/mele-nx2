"""Native Windows process cancellation smoke tests; no dump/assets required."""
import importlib.util
from pathlib import Path
import os
import sys
import tempfile
import subprocess
import threading
import unittest

spec=importlib.util.spec_from_file_location('prepare_sd',Path(__file__).parents[1]/'tools/prepare_sd.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

@unittest.skipUnless(os.name=='nt','Windows only')
class NativeWindowsTests(unittest.TestCase):
    def test_cancel_child(self):
        with tempfile.TemporaryDirectory() as d:
            job=m.Job(lambda _:None);job.stage=Path(d)
            timer=threading.Timer(.4,job.cancel.set);timer.start()
            with self.assertRaises(m.Cancelled):job.run([sys.executable,'-c','import time;time.sleep(30)'],d)
            timer.join()
    def test_cancel_wsl_backend(self):
        with tempfile.TemporaryDirectory() as d:
            job=m.Job(lambda _:None);job.stage=Path(d)
            linux=subprocess.check_output(['wsl','-d','Ubuntu','--','wslpath','-a',Path(d).as_posix()],text=True).strip()
            code='import time,sys;from pathlib import Path;f=Path(sys.argv[1]);\nwhile not f.exists():time.sleep(.05)'
            timer=threading.Timer(.5,job.cancel.set);timer.start()
            with self.assertRaises(m.Cancelled):job.run(['wsl','-d','Ubuntu','--','python3','-c',code,linux+'/cancel.request'],Path(__file__).parents[1])
            timer.join();self.assertTrue((Path(d)/'cancel.request').exists())
    def test_native_failure(self):
        with tempfile.TemporaryDirectory() as d:
            job=m.Job(lambda _:None);job.stage=Path(d)
            with self.assertRaises(m.Blocked):job.run([sys.executable,'-c','raise SystemExit(3)'],d)

if __name__=='__main__':unittest.main()
