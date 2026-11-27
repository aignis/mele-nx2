#!/usr/bin/env python3
"""T514 budget concurrency and optional fault-reporting injection, no GPU required."""
import argparse, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,required=True)
p.add_argument('--vulkan-headers',type=Path,required=True)
p.add_argument('--vma-headers',type=Path,required=True)
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
r=Path(__file__).resolve().parents[3]
for name in ['budget','fault','retry','lifetime']:
 binary=a.output/name
 subprocess.run(['c++','-std=c++20','-pthread',
  '-I'+str(r/'renderer/switch_videocore/diagnostics'),
  '-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(a.vulkan_headers),'-I'+str(a.vma_headers),
  str(r/f'renderer/switch_videocore/tests/t514_{name}_test.cpp'),'-o',str(binary)],check=True)
 subprocess.run([str(binary.resolve())],cwd=a.output,check=True)
 print(name,'PASS')
