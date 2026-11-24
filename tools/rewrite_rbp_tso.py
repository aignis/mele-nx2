#!/usr/bin/env python3
"""Add B1 TSO fences to non-frame base-RBP and arena RBP-index accesses in annotated ARM64 ELF asm.

DMB ISHLD follows loads; DMB ISH precedes stores. Fixed branch displacements
are symbolized before insertion to preserve their original targets. No scratch
registers, flags or memory operations are changed. Frame exclusion requires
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
BASE_RBP = re.compile(r'\[\s*(?:RBP|EBP)\b')
ANY_RBP = re.compile(r'\[[^\]\r\n]*\b(?:RBP|EBP)\b[^\]\r\n]*\]')
PREFIX = re.compile(r'^(?:(?:Prefix\([^)]*\)|LOCK|REP\w*)\s+)+')
PLAIN = re.compile(r'^(?P<indent>[ \t]*)(?P<op>(?:ldr|str|ldur|stur|ldp|stp|ldnp|stnp|ld[1-4]r?|st[1-4]|ldxr|stxr|ldxp|stxp)\w*)'
                   r'\s+(?P<operands>[^\r\n]*\[x\d+(?:,|\])[^\r\n]*)(?P<end>\r?\n|$)', re.M)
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
    # All published local block labels can be reached by dispatch, including
    # indirect transfers whose guard edges are absent from the linear layout.
    # Never inherit the frame of a neighbouring layout block at these entries.
    entries = {0}
    for i, c in enumerate(comments):
        start = comments[i - 1].end() if i else 0
        if re.search(r'^L_fn_0x[0-9a-f]+_loc_0x[0-9a-f]+:', body[start:c.start()], re.M):
            entries.add(i)
    pending = deque((i, False) for i in sorted(entries))
    for i in entries:
        states[i].add(False)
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


def symbolize_numeric_branches(text):
    """Resolve fixed byte displacements inside fixed-width ARM instruction runs.

    Directives/macro syntax end a run. Unknown targets fail closed; no guessed
    instruction sizes, alignment, or numeric offsets survive a changed source.
    The inserted label precedes any store fence at the destination.
    """
    branch = re.compile(r'^(?P<head>[ \t]*(?:b(?:\.[a-z]+)?|bl|cbn?z|tbn?z)\s+)(?P<args>[^/\n]*?)(?P<tail>[ \t]*(?://[^\n]*)?)(?P<nl>\r?\n|$)')
    immediate = re.compile(r'(?P<expr>\.\s*(?P<sign>[+-])\s*(?P<num>0x[0-9a-fA-F]+|[0-9]+)|#?(?:0x[0-9a-fA-F]+|[+-]?[0-9]+))$')
    lines = text.splitlines(keepends=True)
    runs, run = [], []
    for i, line in enumerate(lines):
        code = line.split('//')[0].strip()
        if not code or re.fullmatch(r'[\w.$]+:', code):
            continue
        if code.startswith('.') or ':' in code or ';' in code or not re.match(r'^[a-z][a-z0-9.]*\s*', code):
            if run: runs.append(run)
            run = []
        else:
            run.append(i)
    if run: runs.append(run)
    labels = {}
    replacements = {}
    for run in runs:
        for index, lineno in enumerate(run):
            m = branch.match(lines[lineno])
            if not m: continue
            args = m['args'].rstrip()
            operand_start = args.rfind(',') + 1
            operand_start += len(args[operand_start:]) - len(args[operand_start:].lstrip())
            target = immediate.fullmatch(args[operand_start:])
            if not target: continue
            expr = target[0]
            delta = (int(target['num'], 0) * (-1 if target['sign'] == '-' else 1)
                     if expr.startswith('.') else int(expr.lstrip('#'), 0))
            dest = index + delta // 4
            if delta % 4 or not 0 <= dest < len(run):
                raise ValueError('numeric branch outside fixed-width run: ' + lines[lineno].strip())
            targetline = run[dest]
            label = f'.Lb1_numeric_{targetline}'
            if label in text:
                raise ValueError('reserved B1 numeric label already present')
            labels[targetline] = label
            replacements[lineno] = m['head'] + args[:operand_start] + label + m['tail'] + m['nl']
    return ''.join((labels[i] + ':\n' if i in labels else '') + replacements.get(i, line)
                   for i, line in enumerate(lines))


def index_memory_origin(lower, mem):
    """Prove only direct arena, adjacent arena ADD, or exact flags-helper tail.

    This is deliberately not a general register-provenance analysis. Unproved
    non-arena bases are exposed as indeterminate, never counted as guest/context.
    """
    base = re.search(r'\[(x\d+)\b', mem['operands'])[1]
    if base == 'x28':
        return 'guest_arena'
    prefix = lower[:mem.start()]
    if re.search(r'(?m)^\s*add\s+' + base + r',\s*x28,\s*x\d+\s*\Z', prefix):
        return 'guest_arena_materialized'
    if base == 'x6' and re.search(r'\[x6,\s*#0x9[cd]\]', mem['operands']):
        tail = (r'(?m)^[ \t]*bl\s+_recomp_guest_context_v2\s*\n'
                r'\s*mov\s+x6,\s*x16\s*\n'
                r'\s*ldp\s+x16,\s*x30,\s*\[sp\],\s*#16\s*\n'
                r'(?:\s*strb\s+w[45],\s*\[x6,\s*#0x9[cd]\]\s*\n)*\s*\Z')
        if re.search(tail, prefix):
            return 'internal_flags_context'
    return 'indeterminate'


def validate_index_expression(comment, pc):
    expression = ANY_RBP.search(comment)[0][1:-1]
    reg = r'(?:R(?:AX|BX|CX|DX|SI|DI|BP|SP|[89]|1[0-5])|E(?:AX|BX|CX|DX|SI|DI|BP|SP))'
    term = r'(?:(?:[1248]\*)?' + reg + r'|0x[0-9a-fA-F]+|[0-9]+)'
    if not re.fullmatch(term + r'(?:\s*[+-]\s*' + term + r')*', expression.strip()):
        raise ValueError('unsupported RBP index expression at ' + pc + ': ' + comment)

def rewrite(text, diagnostics=None):
    """Return fenced assembly with preserved branch targets and a site list."""
    edits, sites = [], []
    diagnostics = [] if diagnostics is None else diagnostics
    diagnostic_start = len(diagnostics)
    functions = list(FUNCTION.finditer(text))
    if '_fn_' in text and not functions:
        raise ValueError('unrecognized function annotation')
    for n, fn in enumerate(functions):
        offset = fn.end()
        body = text[offset:functions[n + 1].start() if n + 1 < len(functions) else len(text)]
        if not ANY_RBP.search(body):
            continue
        comments = list(GUEST.finditer(body))
        for ci, c in enumerate(comments):
            if ANY_RBP.search(c[2]) and not BASE_RBP.search(c[2]):
                validate_index_expression(c[2], c[1])
            if ANY_RBP.search(c[2]):
                address = re.search(r'\[\s*(?:RBP|EBP)\s*([^\]]*)\]', c[2])
                if BASE_RBP.search(c[2]) and (not address or not re.fullmatch(r'(?:\s*[+-]\s*(?:0x[0-9a-fA-F]+|[0-9]+|(?:[1248]\*)?(?:R(?:AX|BX|CX|DX|SI|DI|BP|SP|[89]|1[0-5])|E(?:AX|BX|CX|DX|SI|DI|BP|SP))))*', address[1])):
                    raise ValueError('unsupported RBP base expression at ' + c[1] + ': ' + c[2])
                end = comments[ci + 1].start() if ci + 1 < len(comments) else len(body)
                lowered = body[c.end():end]
                for armline in lowered.splitlines():
                    arm = re.match(r'\s*([a-z0-9]+)\s+[^/]*\[(?:x[0-9]+|sp)\b', armline)
                    if arm and not re.fullmatch(r'(?:ldr|str|ldur|stur|ldp|stp|ldnp|stnp|ld[1-4]r?|st[1-4]|ldxr|stxr|ldxp|stxp|ldapr|ldar|stlr|ldaxr|stlxr|ldaxp|stlxp|ld\w*al|casal|swpal)(?:s?[bhw])?', arm[1]):
                        raise ValueError('unsupported ARM memory lowering at ' + c[1] + ': ' + armline.strip())
                # LEA/prefetch/NOP are address-only. All other base accesses must
                # have a supported emitted memory instruction, or fail closed.
                _, op, _ = instruction(c[2])
                if op not in {'LEA', 'NOP', 'PREFETCHT0', 'PREFETCHT1', 'PREFETCHT2', 'PREFETCHNTA', 'PREFETCHW', 'PREFETCHWT1'}:
                    if not re.search(r'\b(?:ldr\w*|str\w*|ldur\w*|stur\w*|ldp|stp|ldnp|stnp|ld[1-4]r?|st[1-4]|ldapr\w*|ldar\w*|stlr\w*|ld\w*al\w*|cas\w*|swp\w*)\s', lowered):
                        raise ValueError('unsupported RBP lowering at ' + c[1])
        decoded = [instruction(c[2]) for c in comments]
        has_frame = any(t == 'MOV RBP, RSP' for t, _, _ in decoded)
        reassigned = any(writes_rbp(*ins) for ins in decoded)
        proof = frame_proof(comments, body) if has_frame and not reassigned else None
        for i, c in enumerate(comments):
            if not ANY_RBP.search(c[2]):
                continue
            indexed = not BASE_RBP.search(c[2])
            if not indexed and proof is not None and proof[i] == {True}:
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
                if indexed:
                    origin = index_memory_origin(lower, mem)
                    diagnostics.append(dict(function=fn[1], guest_pc=c[1], guest=c[2],
                                            arm=mem[0].strip(), origin=origin, ordered=fenced))
                    if origin not in {'guest_arena', 'guest_arena_materialized'}:
                        continue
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
    if edits:
        symbolic = symbolize_numeric_branches(text)
        if symbolic != text:
            del diagnostics[diagnostic_start:]
            return rewrite(symbolic, diagnostics)
    chunks, previous = [], 0
    for at, addition in sorted(edits):
        chunks.extend((text[previous:at], addition))
        previous = at
    chunks.append(text[previous:])
    return ''.join(chunks), sites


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
        diagnostics = []
        converted, sites = rewrite(data.decode('utf-8'), diagnostics)
        output = converted.encode('utf-8')
        (dest / path.name).write_bytes(output)
        rows.append(dict(file=path.name,input_sha256=digest(data),output_sha256=digest(output),
                         changed=data!=output,barriers=len(sites),sites=sites,index_diagnostics=diagnostics))
    result = dict(files=len(rows),changed_files=sum(r['changed'] for r in rows),
                  barriers=sum(r['barriers'] for r in rows),seconds=time.monotonic()-started,rows=rows)
    (dest / 'b1-manifest.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))


if __name__ == '__main__':
    main()
