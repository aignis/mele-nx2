from pathlib import Path
import subprocess, tempfile
r=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(prefix='t56-videoout-') as d:
 for mode in [None,0,1]:
  exe=str(Path(d)/str(mode))
  c=['aarch64-linux-gnu-gcc','-static','-O2','-DLIFT_VIDEOCORE','-DLIFT_VIDEOOUT_TEST','-I'+str(r/'runtime/switch/source'),'-I'+str(r/'runtime/common')]
  if mode is not None:c+=['-DLIFT_VIDEOOUT_REQUEST_720P='+str(mode)]
  c += [str(r/x) for x in ['runtime/switch/test/test_videoout.c','runtime/switch/source/lift_videoout.c','tests/e2_videocore_bridge/test_videoout_mock.c']]+['-o',exe]
  subprocess.run(c,check=True)
  subprocess.run(['timeout','20s','qemu-aarch64-static',exe],check=True)
