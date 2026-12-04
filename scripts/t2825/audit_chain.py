#!/usr/bin/env python3
"""Fail-closed AArch64 object call-closure gate for a no-FP HLE entry.

Run on the actual selected object(s), not on compiler flags or source alone.
Unresolved and indirect edges require further evidence and never yield PASS.
This gate cannot certify a subpath of a monolithic function.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


def parse(text):
    functions = {}
    current = None
    last = None
    for line in text.splitlines():
        match = re.match(r"^\s*[0-9a-f]+ <([^>]+)>:$", line)
        if match:
            current = functions.setdefault(match[1], dict(instructions=[], edges=[], indirect=[]))
            last = None
            continue
        if current is None:
            continue
        insn = re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(\S+)\s*(.*)$", line)
        if insn:
            address, opcode, mnemonic, operands = insn.groups()
            last = dict(address=address, opcode=opcode, mnemonic=mnemonic, operands=operands)
            current['instructions'].append(last)
            if mnemonic in ('blr', 'br', 'blraa', 'blrab', 'braa', 'brab'):
                current['indirect'].append(last)
            # Register operands and all FP/system control references count, including
            # integer load/store instructions addressing SIMD registers.
            clean = operands.split('//')[0]
            if mnemonic in ('b', 'bl', 'cbz', 'cbnz', 'tbz', 'tbnz', 'adr', 'adrp') or mnemonic.startswith('b.'):
                clean = ''  # A hex branch address such as b24 is not SIMD b24.
            last['fp_simd'] = bool(re.search(r'\b(?:[vqbhsd]\d{1,2}|fpcr|fpsr|fpmr)\b', clean)) or mnemonic.startswith('f')
            last['unknown'] = mnemonic in ('.inst', '.word')
            target = re.search(r'<([^>+]+)(?:\+[^>]+)?>', operands)
            if mnemonic in ('bl', 'b') and target:
                # A relocation on the following line supersedes objdump's
                # placeholder target (commonly the start of the current function).
                last['target'] = target[1]
        reloc = re.search(r'R_AARCH64_(?:CALL26|JUMP26)\s+(\S+)', line)
        if reloc and last is not None:
            target = reloc[1]
            if target.startswith('.text.'):
                target = target[6:]
            # Nonzero addends cannot safely identify a function entry here.
            last['target'] = target
    for name, function in functions.items():
        function['edges'] = sorted({i['target'] for i in function['instructions'] if 'target' in i and i['target'] != name})
    return functions


def closure(functions, root):
    pending = [root]
    seen = set()
    unresolved = set()
    fp = []
    indirect = []
    unknown = []
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        if name not in functions:
            unresolved.add(name)
            continue
        function = functions[name]
        fp.extend(dict(function=name, **i) for i in function['instructions'] if i['fp_simd'])
        unknown.extend(dict(function=name, **i) for i in function['instructions'] if i['unknown'])
        indirect.extend(dict(function=name, **i) for i in function['indirect'])
        pending.extend(function['edges'])
    return dict(root=root, status='PASS_SCALAR_CLOSED_CHAIN' if not (unresolved or fp or indirect or unknown) else 'NOT_ELIGIBLE',
                reachable=sorted(seen), unresolved=sorted(unresolved), fp_simd=fp, indirect=indirect, unknown=unknown)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--object', action='append', required=True)
    p.add_argument('--root', action='append', required=True)
    p.add_argument('--objdump', default='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    functions = {}
    inputs = []
    for filename in args.object:
        path = Path(filename)
        text = subprocess.check_output([args.objdump, '-dr', str(path)], text=True)
        parsed = parse(text)
        duplicates = functions.keys() & parsed.keys()
        if duplicates:
            raise SystemExit('ambiguous function ownership: ' + ','.join(sorted(duplicates)))
        functions.update(parsed)
        inputs.append(dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    report = dict(inputs=inputs, roots=[closure(functions, root) for root in args.root],
                  limitations=['Object closure only; no subpath or exception-handler certification.',
                               'Link selection, reentry and guest-state equivalence require independent gates.'])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    for result in report['roots']:
        print(result['root'], result['status'], 'reachable', len(result['reachable']), 'unresolved', len(result['unresolved']),
              'fp_simd', len(result['fp_simd']), 'indirect', len(result['indirect']))


if __name__ == '__main__':
    main()
