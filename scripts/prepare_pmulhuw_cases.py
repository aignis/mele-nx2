"""Build actual x86 encodings covering packed high-word alias/width/memory cases."""
from pathlib import Path
import sys

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
image = bytearray(0x2000)
cases = []
def emit(data, name):
    pc = 0x1000 + len(cases) * 16
    image[pc:pc+len(data)] = data
    cases.append(f'{pc:x}: {name}')

for opcode, name in ((0xe4, 'PMULHUW'), (0xe5, 'PMULHW')):
    for d, s in ((0, 1), (1, 1), (9, 15), (4, None)):
        rex = (4 if d >= 8 else 0) | (1 if s is not None and s >= 8 else 0)
        b = bytes([0x66]) + (bytes([0x40 | rex]) if rex else b'')
        b += bytes([0x0f, opcode, (0xc0 if s is not None else 0) | ((d & 7) << 3) | ((s or 0) & 7)])
        emit(b, f'{name} X{d}, ' + (f'X{s}' if s is not None else '[RAX]'))
    for width in (128, 256):
        for d, a, b in ((0, 1, 2), (1, 1, 3), (2, 1, 2), (3, 3, 3), (9, 10, 15), (4, 5, None)):
            p1 = (0 if d >= 8 else 0x80) | 0x40 | (0 if b is not None and b >= 8 else 0x20) | 1
            p2 = ((~a & 15) << 3) | (4 if width == 256 else 0) | 1
            modrm = (0xc0 if b is not None else 0) | ((d & 7) << 3) | ((b or 0) & 7)
            emit(bytes([0xc4, p1, p2, opcode, modrm]), f'V{name}.{width} dst={d} s1={a} s2={b}')
(out/'cases.bin').write_bytes(image)
(out/'listing.txt').write_text('\n'.join(cases)+'\n')
print(f'PMUL_WORD_FIXTURES encodings={len(cases)} unsigned=16 signed_regression=16')
