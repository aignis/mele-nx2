"""Resume only complete retained windows after local collector interruption."""
from pathlib import Path
import json
import subprocess
import sys

TASK=sys.argv[1];RESUME=True
R=Path('V:/masseffect/me1-sw2');O=R/'out'/TASK
namespace=dict(TASK=TASK,RESUME=True)
try:
    exec(compile((Path(__file__).parent/'capture_batch.py').read_text(),str(Path(__file__).parent/'capture_batch.py'),'exec'),namespace)
finally:
    # This is the exact guest loaded by measure.py, never a pidof-based kill.
    if 'pid' in namespace:
        namespace['shell']('echo t3092_resumed_complete > '+namespace['remote']+'/stop-reason; kill -INT '+str(namespace['pid']))
        p=subprocess.run([sys.executable,str(O/'collect.py')],stdout=(O/'resumed-collect.stdout').open('w'),stderr=(O/'resumed-collect.stderr').open('w'),timeout=120)
        assert p.returncode==0
