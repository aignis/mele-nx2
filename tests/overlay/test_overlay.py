"""Render the production glyph rectangles and compare with an independent bitmap rasterizer."""
from pathlib import Path
import re
import subprocess
import os
import shutil
root = Path(__file__).resolve().parents[2]
out = root / 'out' / 'overlay-test'
out.mkdir(parents=True, exist_ok=True)
exe = out / 'test_overlay.exe'
ppm = out / 'overlay.ppm'
compiler = os.environ.get('CC') or shutil.which('clang') or r'C:\Program Files\LLVM\bin\clang.exe'
subprocess.run([compiler, '-D_CRT_SECURE_NO_WARNINGS', '-std=c11', '-Wall', '-Wextra', '-Werror',
                str(root / 'tests/overlay/test_overlay.c'),
                str(root / 'runtime/switch/source/overlay.c'), '-o', str(exe)], check=True)
subprocess.run([str(exe), str(ppm)], check=True)
font = (root / 'runtime/switch/source/overlay_font8x8.h').read_text()
rows = re.findall(r'\{\s*((?:0x[0-9a-fA-F]+\s*,?\s*){8})\}', font)
assert len(rows) == 128
font = [[int(v, 16) for v in re.findall(r'0x[0-9a-fA-F]+', row)] for row in rows]
w, h = 240, 320
expected = bytearray(w * h * 3)
for line, text in [(18, 'HELLO 123'), (19, 'overlay test!')]:
    for col, char in enumerate(text):
        for gy, bits in enumerate(font[ord(char)]):
            for gx in range(8):
                if bits & (1 << gx):
                    for dy in range(2):
                        for dx in range(2):
                            x, y = (col * 8 + gx) * 2 + dx, (line * 8 + gy) * 2 + dy
                            expected[(y * w + x) * 3:(y * w + x) * 3 + 3] = b'\xff' * 3
actual = ppm.read_bytes()
assert actual == b'P6\n240 320\n255\n' + expected, 'PPM differs from reference bitmap'
print('PASS: overlay PPM matches independent bitmap and ring wraps:', ppm)


