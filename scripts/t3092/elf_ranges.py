"""Derive conservative import-carrier intervals from the exact T3074 ELF.

PC is the next instruction to execute. Endpoints are exclusive. These are
bridge-local carriers, not an unwinder and not evidence for arbitrary callees.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

EXPECTED = '7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c'


def derive(elf, expected=EXPECTED):
    digest = hashlib.file_digest(Path(elf).open('rb'), 'sha256').hexdigest()
    if digest != expected:
        raise ValueError('ELF identity mismatch')
    target = str(elf).replace('\\', '/').replace('V:/', '/mnt/v/')
    cmd = ['aarch64-linux-gnu-objdump', '-d', '--disassemble=_recomp_call_shim', target]
    if sys.platform == 'win32':
        cmd = ['wsl', '-d', 'Ubuntu', '--', *cmd]
    dis = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    ins = []
    for line in dis.splitlines():
        m = re.match(r'\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+(.*)', line)
        if m:
            ins.append((int(m[1], 16), re.sub(r'\s+', ' ', m[2]).strip()))

    def find(pattern):
        found = [pc for pc, op in ins if re.fullmatch(pattern, op)]
        if len(found) != 1:
            raise ValueError(f'Nonunique/missing instruction {pattern}: {found}')
        return found[0]

    tag = find(r'orr x29, x1, x17, lsl #63')
    restore = [pc for pc, op in ins if op == 'ldp x29, x30, [sp, #64]']
    if len(restore) != 2:
        raise ValueError('Expected fallback and successful fast restores')
    slow = find(r'sub sp, sp, #0x360')
    saved = find(r'str x1, \[sp, #744\]')
    pop = find(r'add sp, sp, #0x360')
    call = find(r'blr x16')
    fallback = find(r'and x1, x29, #0x7fffffffffffffff')
    branch_slow = find(r'b [0-9a-f]+ <_recomp_call_shim\+0x214>')
    # Each successor observes completed writes, never the pre-instruction state.
    ranges = [
        (ins[0][0], tag + 4, 'x1', None, 'entry/fast-save'),
        (tag + 4, restore[0] + 4, 'x29_low63', None, 'fast/call/fallback'),
        (restore[0] + 4, branch_slow + 4, 'x1', None, 'fallback-restored'),
        (branch_slow + 4, restore[1] + 4, 'x29_low63', None, 'fast-success'),
        (restore[1] + 4, slow, 'unknown', None, 'fast-return-restored'),
        (slow, saved + 4, 'x1', None, 'slow-save'),
        (saved + 4, pop + 4, 'stack_sp_plus', 744, 'slow-frame'),
        (pop + 4, ins[-1][0] + 4, 'x1', None, 'slow-return'),
    ]
    assert call < fallback < restore[0] < branch_slow < restore[1] < slow
    assert all(a < b for a, b, *_ in ranges)
    assert all(a[1] == b[0] for a, b in zip(ranges, ranges[1:]))
    return dict(elf_sha256=digest, pc_semantics='next instruction; half-open intervals',
                scope='Bridge PC only; arbitrary callee/reentry attribution requires T3091 validation',
                ranges=[dict(begin=hex(a), end=hex(b), carrier=c, offset=o, phase=p)
                        for a, b, c, o, p in ranges]), dis


if __name__ == '__main__':
    result, dis = derive(sys.argv[1])
    out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / 'elf-ranges.json').write_text(json.dumps(result, indent=2) + '\n')
    (out / 'shim.dis').write_text(dis)
    print(json.dumps(result))
