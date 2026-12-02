"""Recordable transformation of a retained sealed table."""
from pathlib import Path
import subprocess,sys
p=subprocess.run([sys.executable,sys.argv[1]],input=Path(sys.argv[2]).read_bytes(),capture_output=True,check=True)
Path(sys.argv[3]).write_bytes(p.stdout)
