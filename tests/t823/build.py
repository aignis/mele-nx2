"""Build complete isolated77 input set; never create an NRO or write permanent corpus."""
from pathlib import Path
import subprocess,sys
r=Path(__file__).resolve().parents[2]
for script in ['corpus.py','runtime.py']:
 subprocess.run([sys.executable,str(r/'tests/t823'/script)],check=True)
