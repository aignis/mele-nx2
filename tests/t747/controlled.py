"""Controlled GUI subprocess: delay output creation, create no images, stop only own child."""
import json,subprocess,sys,time
from pathlib import Path
out=Path(sys.argv[1]);time.sleep(2);out.mkdir(parents=True)
child=subprocess.Popen([sys.executable,'-c','import time;time.sleep(90)'])
(out/'qemu.log').write_text('CONTROLLED process: no QEMU, no images\n')
(out/'child.json').write_text(json.dumps(dict(pid=child.pid)))
try:
    deadline=time.monotonic()+30
    while not (out/'stop.request').exists() and time.monotonic()<deadline:time.sleep(.05)
finally:
    child.terminate();child.wait(timeout=5)
(out/'result.json').write_text(json.dumps(dict(reason='STOP_REQUESTED',controlled=True,child_rc=child.returncode,child_reaped=True)))
