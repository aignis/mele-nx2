#!/usr/bin/env python3
"""T1615 (ISA completa del 133): run canonical ISA runner + finalize133.py under WSL."""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
RUNNER = Path("/mnt/v/masseffect/me1-sw2/out/isa-candidate-runner/runner.py")
CONFIG = HERE / "candidate133.json"
FINALIZE = HERE / "finalize133.py"

subprocess.run([sys.executable, str(RUNNER), str(CONFIG)], check=True)
subprocess.run([sys.executable, str(FINALIZE)], check=True)
