#!/usr/bin/env python3
"""Run from preserved WSL banks; run.py waits for the E2 reservation to be released."""
from pathlib import Path
import subprocess
r=Path(__file__).resolve().parents[2]
for name in ['build','build_candidate','build_historical','run','run_isolated','compare','seal']:
 subprocess.run(['python3',str(r/'tests/t751'/f'{name}.py')],cwd=r,check=True)
