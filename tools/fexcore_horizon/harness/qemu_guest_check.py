#!/usr/bin/env python3
"""Guest-blob control only: does not execute FEXCore, Horizon or kaiHEN."""
import pathlib, subprocess, sys, re, json
b = pathlib.Path(sys.argv[1]).resolve()
(b / 'guest.s').write_text('.global _start\n_start:\n.incbin "gen/harness/mov.bin"\n')
for cmd in [['as', '--64', 'guest.s', '-o', 'guest.o'], ['ld', '-o', 'guest.elf', 'guest.o']]:
    subprocess.run(cmd, cwd=b, check=True)
with (b / 'qemu-guest.stderr').open('w') as f:
    run = subprocess.run(['timeout', '5', 'qemu-x86_64-static', '-strace', '-singlestep', '-d', 'cpu,in_asm', '-D', str(b / 'qemu-guest.log'), 'guest.elf'], cwd=b, stderr=f, stdout=f)
trace = (b / 'qemu-guest.log').read_text()
last = trace.split('----------------')[-1]
blob = (b / 'gen/harness/mov.bin').read_bytes()
assert blob[-1] == 0xf4 and run.returncode == -11
assert 'OBJD-T: f4' in last or re.search(r'\bhlt\b', last)
for reg, value in {'RAX':'ffffffffffffffff', 'RBX':'ffffffffffffffff', 'RCX':'ffffffffffffffff', 'RDX':'deadbeefbad0dad1', 'R15':'deadbeefbad0dad1'}.items():
    assert re.search(reg + r'\s*=\s*' + value, last)
assert int(re.search(r'RIP=([0-9a-f]+)', last)[1],16) == 0x401000 + len(blob) - 1
err = (b / 'qemu-guest.stderr').read_text()
assert not re.search(r'^\d+\s+\w+\(', err, re.M), err
print('PASS guest control: final HLT reached, 5 registers matched, zero guest syscalls; HLT SIGSEGV expected in QEMU user mode. Does not validate FEXCore/Horizon/kaiHEN.')
