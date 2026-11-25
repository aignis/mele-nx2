#!/usr/bin/env python3
"""The session no longer reopens/closes its reserved partial fd: run T166 cases."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1]/'t166_boot/run.py'),run_name='__main__')
