"""Compatibility entry for the current real GPU color/drain validation."""
from pathlib import Path
import runpy,sys
if len(sys.argv)!=2 or sys.argv[1] not in ['2268','1686']:
 raise SystemExit('usage: run.py 2268|1686 (legacy run3 evidence remains archived)')
runpy.run_path(str(Path(__file__).with_name('run_color.py')),run_name='__main__')
