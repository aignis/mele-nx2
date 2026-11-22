"""Exact integer oracle, with no floating-point/NaN comparison tolerance."""
from pathlib import Path
import re
import struct
import sys

out = Path(sys.argv[1])
words = [0, 1, 2, 0x7fff, 0x8000, 0xfffe, 0xffff, 0x1234,
         0xabcd, 0x100, 0xff, 0x5555, 0xaaaa, 0x8001, 0x7ffe, 3]
record = 872
tests = [line.split('\t') for line in (out/'tests.txt').read_text().splitlines()]
requested = {int(line.split(':', 1)[0], 16) for line in (out/'listing.txt').read_text().splitlines()}
executed = {int(row[1], 16) for row in tests}
assert len(requested) == 32 and requested == executed, ('missing encodings', requested - executed)
assert len(tests) == 56

def word(trial, n):
    return 0xffff if trial == 0 else 0 if trial == 1 else words[n & 15]

def expected(text, trial):
    op = text.split()[0]
    vex, signed = op.startswith('v'), op.endswith('hw')
    regs = [int(r) for r in re.findall(r'[xy]mm(\d+)', text)]
    dst, s1 = regs[0], regs[1] if vex else regs[0]
    memory = '[' in text
    count = 16 if 'ymm' in text else 8
    vectors = [[word(trial, i*3+lane+trial) for lane in range(16)] for i in range(16)]
    a = vectors[s1][:count]
    b = [word(trial, 256+lane+trial*3) for lane in range(count)] if memory else vectors[regs[-1]][:count]
    def high(a, b):
        if signed:
            a = a - 65536 if a & 0x8000 else a
            b = b - 65536 if b & 0x8000 else b
        return (a*b >> 16) & 0xffff
    vectors[dst][:count] = [high(x, y) for x, y in zip(a, b)]
    if vex and count == 8:
        vectors[dst][8:] = [0]*8
    return b''.join(struct.pack('<16H', *v) for v in vectors)

def verify(buf):
    assert len(buf) == len(tests)*8*record
    for index, row in enumerate(tests):
        for trial in range(8):
            off = (index*8+trial)*record
            assert struct.unpack_from('<I', buf, off)[0] == 0, (index, trial, 'fault')
            actual = buf[off+152:off+152+512]
            assert actual == expected(row[3], trial), (index, trial, row[3], 'vector bytes')
            mem = b''.join(struct.pack('<H', word(trial, 240+lane+trial*3)) for lane in range(64))
            assert buf[off+744:off+872] == mem, (index, trial, 'source memory changed')

for name in ('native.bin', 'asm.bin'):
    buf = (out/name).read_bytes()
    verify(buf)
    # Prove the oracle rejects a corrupted result rather than just agreeing with x86.
    bad = bytearray(buf); bad[152] ^= 1
    try:
        verify(bad)
    except AssertionError:
        pass
    else:
        raise AssertionError('oracle accepted corrupted output')
assert any(expected(row[3], 0) != expected(row[3].replace('huw', 'hw'), 0)
           for row in tests if 'huw' in row[3])
print(f'PMUL_HIGH_EXACT_PASS tests={len(tests)} trials=8 executions_per_arch={len(tests)*8} '
      f'vector_bytes_per_arch={len(tests)*8*512} memory_bytes_per_arch={len(tests)*8*128} '
      'NaN_tolerance=0 corrupt_output_rejected=2 signed_unsigned_distinguished=1')
