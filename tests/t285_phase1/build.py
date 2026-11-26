#!/usr/bin/env python3
"""TORRE build recipe; all downloads and products remain under out/t285.
python3 tests/t285_phase1/build.py
python3 tests/t285_phase1/run.py out/t285/smoke-01 --smoke --wait-bank --timeout 300
After checking smoke evidence:
python3 tests/t285_phase1/run.py out/t285/cartela-01 --wait-bank --timeout 2400
"""
import subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
for step,extra in [('sysroot.py',[str(ROOT/'out/t285/sysroot')]),('prepare.py',[]),('build_glslang.py',[]),('build_video.py',[]),('build_support.py',[]),('build_runtime.py',[])]:
 subprocess.run([sys.executable,str(HERE/step),*extra],check=True)
