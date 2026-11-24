#!/usr/bin/env python3
"""Add B1 TSO fences to non-frame base-RBP accesses in annotated ARM64 ELF asm.

Only DMB ISHLD (after load) / DMB ISH (before store) are inserted. No scratch
registers, flags or existing instructions are changed. Frame exclusion requires
both the whole-function MOV RBP,RSP/no-reassignment signature and a CFG proof at
the access. Unknown/unreachable entry states are ordered conservatively.
Input is the annotated PS4Recomp corpus, not arbitrary ARM assembly. No in-place
mode exists. Existing LDAPR/STLR/LSE operations and already fenced accesses stay
intact. The separate rewrite_acquire_release.py compatibility pass is unchanged.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import re
import time

FUNCTION = re.compile(r'^_fn_(0x[0-9a-f]+):[ \t]*\r?$', re.M)
GUEST = re.compile(r'^[ \t]*// (0x[0-9a-f]+): ([^\r\n]+)', re.M)
BASE_RBP = re.compile(r'\[(?:RBP|EBP)(?:[+\-\]])')
ANY_RBP = re.compile(r'\[[^\]\r\n]*\b(?:RBP|EBP)\b[^\]\r\n]*\]')
PREFIX = re.compile(r'^(?:(?:Prefix\([^)]*\)|LOCK|REP\w*)\s+)+')
PLAIN = re.compile(r'^(?P<indent>[ \t]*)(?P<op>(?:ldr|str|ldur|stur|ldp|stp|ldnp|stnp)\w*)'
                   r'\s+(?P<operands>[^\r\n]*\[x28,\s*x\d+[^\r\n]*)(?P<end>\r?\n|$)', re.M)
LOCAL_BRANCH = re.compile(r'\b(?:b(?:\.[a-z]+)?|cbn?z|tbn?z)\s+[^\r\n]*?L_fn_0x[0-9a-f]+_loc_(0x[0-9a-f]+)')
READ_ONLY = {'CMP', 'TEST', 'PUSH', 'CALL', 'JMP', 'BT', 'PREFETCHT0',
             'PREFETCHT1', 'PREFETCHT2', 'PREFETCHNTA', 'NOP'}
REGS = {'RBP', 'EBP', 'BP', 'BPB'}


def instruction(comment):
    text = PREFIX.sub('', comment.strip())
    op, _, args = text.partition(' ')
    return text, op, [a.strip() for a in args.split(',')]


def writes_rbp(text, op, args):
    if text == 'MOV RBP, RSP' or text == 'POP RBP' or op == 'LEAVE':
        return False
    return op not in READ_ONLY and (args[0] in REGS or (op == 'XCHG' and any(a in REGS for a in args)))


def frame_proof(comments, body):
    """May-frame states on emitted local branches; merging needs all paths safe."""
    states = [set() for _ in comments]
    if not comments:
        return states
    pcs = {c[1]: n for n, c in enumerate(comments)}
    if len(pcs) != len(comments):
        raise ValueError('duplicate guest PC within function')
    pending = deque([(0, False)])
    states[0].add(False)
    while pending:
        i, state = pending.popleft()
        c = comments[i]
        text, op, args = instruction(c[2])
        if text == 'MOV RBP, RSP':
            state = True
        elif text == 'POP RBP' or op == 'LEAVE' or writes_rbp(text, op, args):
            state = False
        end = comments[i + 1].start() if i + 1 < len(comments) else len(body)
        successors = []
        if op.startswith(('J', 'LOOP')):
            successors += [pcs[pc] for pc in LOCAL_BRANCH.findall(body[c.end():end]) if pc in pcs]
        if op not in {'JMP', 'RET', 'RETF', 'UD2', 'HLT'} and i + 1 < len(comments):
            successors.append(i + 1)
        for j in successors:
            if state not in states[j]:
                states[j].add(state)
                pending.append((j, state))
    return states


def rewrite(text):
    """Return exact original text plus fence insertions, and a reviewable site list."""
    edits, sites = [], []
    functions = list(FUNCTION.finditer(text))
    if '_fn_' in text and not functions:
        raise ValueError('unrecognized function annotation')
    for n, fn in enumerate(functions):
        offset = fn.end()
        body = text[offset:functions[n + 1].start() if n + 1 < len(functions) else len(text)]
        if not ANY_RBP.search(body):
            continue
        comments = list(GUEST.finditer(body))
        decoded = [instruction(c[2]) for c in comments]
        has_frame = any(t == 'MOV RBP, RSP' for t, _, _ in decoded)
        reassigned = any(writes_rbp(*ins) for ins in decoded)
        proof = frame_proof(comments, body) if has_frame and not reassigned else None
        for i, c in enumerate(comments):
            if not BASE_RBP.search(c[2]):
                continue
            if proof is not None and proof[i] == {True}:
                continue
            end = comments[i + 1].start() if i + 1 < len(comments) else len(body)
            lower = body[c.end():end]
            for mem in PLAIN.finditer(lower):
                op = mem['op']
                load = op.startswith('ld')
                # Test adjacency at the instruction boundary, excluding comments.
                suffix = lower[mem.end():]
                prefix = lower[:mem.start()]
                fenced = bool(re.match(r'\s*dmb\s+ish(?:ld)?\b', suffix)) if load else bool(re.search(r'dmb\s+ish\s*$', prefix))
                if fenced:
                    continue
                newline = mem['end'] or ('\r\n' if '\r\n' in text else '\n')
                at = offset + c.end() + (mem.end() if load else mem.start())
                fence = mem['indent'] + ('dmb ishld' if load else 'dmb ish') + newline
                # An EOF load still needs a separator before the appended fence.
                if load and not mem['end']:
                    fence = newline + fence
                edits.append((at, fence))
                sites.append(dict(function=fn[1],guest_pc=c[1],guest=c[2],arm=mem[0].strip(),
                                  fence='dmb ishld' if load else 'dmb ish',offset=at))
    if len({at for at, _ in edits}) != len(edits):
        raise ValueError('overlapping fence insertions')
    for at, addition in sorted(edits, reverse=True):
        text = text[:at] + addition + text[at:]
    return text, sites


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('destination', type=Path)
    ap.add_argument('--inventory', type=Path, help='require the exact source set/SHA-256 of a staged corpus')
    args = ap.parse_args()
    source, dest = args.source.resolve(), args.destination.resolve()
    if dest == source or source in dest.parents or dest in source.parents or dest.exists():
        ap.error('destination must be a fresh, disjoint directory (no in-place mode)')
    paths = sorted(source.glob('*.s'))
    if not paths:
        ap.error('no annotated .s files')
    expected = None
    if args.inventory:
        expected = {x['name'] + '.s': x['source_sha256'] for x in json.loads(args.inventory.read_text())}
        if set(expected) != {p.name for p in paths}:
            ap.error('inventory file set differs')
        # Validate the whole corpus before creating any outputs.
        for p in paths:
            if digest(p.read_bytes()) != expected[p.name]:
                ap.error('inventory hash differs: ' + p.name)
    dest.mkdir(parents=True)
    started = time.monotonic()
    rows = []
    for path in paths:
        data = path.read_bytes()
        if expected and digest(data) != expected[path.name]:
            raise ValueError('input changed after validation: ' + path.name)
        converted, sites = rewrite(data.decode('utf-8'))
        output = converted.encode('utf-8')
        (dest / path.name).write_bytes(output)
        rows.append(dict(file=path.name,input_sha256=digest(data),output_sha256=digest(output),
                         changed=data!=output,barriers=len(sites),sites=sites))
    result = dict(files=len(rows),changed_files=sum(r['changed'] for r in rows),
                  barriers=sum(r['barriers'] for r in rows),seconds=time.monotonic()-started,rows=rows)
    (dest / 'b1-manifest.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))


if __name__ == '__main__':
    main()
