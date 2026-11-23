"""Run the original E2 ARM64 suite and retain command/stdout/stderr verbatim."""
from pathlib import Path
import subprocess,json
root=Path.home()/'e3-t8b-pair-20261123';cmd=['bash',str(root/'e2/tests/e2_videocore_bridge/run.sh'),str(root/'e2-suite')]
p=subprocess.run(cmd,capture_output=True,text=True);(root/'e2-suite.log').write_text(p.stdout+p.stderr);(root/'e2-suite-result.json').write_text(json.dumps(dict(command=cmd,exit=p.returncode),indent=2));print(p.stdout+p.stderr);raise SystemExit(p.returncode)
