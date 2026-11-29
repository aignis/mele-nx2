"""Compatibility entry; T937 performs automatic authorized-device selection.
Offline by default; --execute enables physical ADB. See tests/t937/thor.py --help.
"""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).resolve().parents[1]/'t937/thor.py'),run_name='__main__')
