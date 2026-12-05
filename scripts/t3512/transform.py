"""Conservative switch conversion of contiguous top-level HLE operation tests.

Comments/literals are masked for parsing; original bodies are emitted verbatim.
Shared effects, directives, duplicate IDs, else branches and non-pure tests split
runs. Source input is never overwritten. No dependency on fixed source offsets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re


def mask_c(s):
    pattern = r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\[\s\S]|[^"\\])*"|\'(?:\\[\s\S]|[^\'\\])*\''
    return re.sub(pattern, lambda m: ''.join('\n' if c == '\n' else ' ' for c in m[0]), s)


def close(s, p, left='(', right=')'):
    assert s[p] == left
    depth = 1
    for q in range(p + 1, len(s)):
        depth += (s[q] == left) - (s[q] == right)
        if not depth:
            return q + 1
    raise ValueError('Unbalanced delimiter at %d' % p)


def skip(s, p):
    while p < len(s) and s[p].isspace():
        p += 1
    return p


def operation_ids(condition):
    tokens = re.findall(r'\|\||==|[A-Za-z_]\w*|[()]|\S', condition)
    pos, ids = 0, []
    def atom():
        nonlocal pos
        if pos < len(tokens) and tokens[pos] == '(':
            pos += 1
            expr()
            if pos >= len(tokens) or tokens[pos] != ')':
                raise ValueError()
            pos += 1
        else:
            if tokens[pos:pos+2] != ['operation', '==']:
                raise ValueError()
            pos += 2
            if pos >= len(tokens) or not re.fullmatch(r'LIFT_OP_\w+', tokens[pos]):
                raise ValueError()
            ids.append(tokens[pos])
            pos += 1
    def expr():
        nonlocal pos
        atom()
        while pos < len(tokens) and tokens[pos] == '||':
            pos += 1
            atom()
    try:
        expr()
        return list(dict.fromkeys(ids)) if pos == len(tokens) else None
    except (ValueError, IndexError):
        return None


def transform(source):
    masked = mask_c(source)
    definition = re.search(r'static\s+uint64_t\s+hle_dispatch_body\s*\([^;{}]*\)\s*\{', masked)
    if not definition:
        raise ValueError('Missing hle_dispatch_body definition')
    start = definition.end() - 1
    end = close(masked, start, '{', '}')
    marker = re.search(r'if\s*\(\s*me1_math_dispatch_op\s*\(', masked[start:end])
    if not marker:
        raise ValueError('Missing math provider anchor')
    anchor = masked.find('}', start + marker.start(), end) + 1
    candidates, depth, p = [], 0, start + 1
    while p < end - 1:
        if masked[p] == '{':
            depth += 1
        elif masked[p] == '}':
            depth -= 1
        elif depth == 0 and p >= anchor and re.match(r'if\b', masked[p:]):
            cs = skip(masked, p + 2)
            if masked[cs] == '(':
                ce = close(masked, cs)
                ids = operation_ids(masked[cs + 1:ce - 1])
                bs, be = skip(masked, ce), None
                if masked[bs] == '{':
                    be = close(masked, bs, '{', '}')
                elif re.match(r'return\b', masked[bs:]):
                    semi = masked.find(';', bs, end)
                    if semi >= 0:
                        be = semi + 1
                if ids and be:
                    after = skip(masked, be)
                    if not re.match(r'else\b', masked[after:]) and not re.search(r'\bgoto\b', masked[bs:be]):
                        candidates.append((p, bs, be, ids))
                        p = be
                        continue
        p += 1
    runs, current, used = [], [], set()
    for item in candidates:
        gap = masked[current[-1][2]:item[0]] if current else ''
        if current and (gap.strip() or used.intersection(item[3])):
            runs.append(current)
            current, used = [], set()
        current.append(item)
        used.update(item[3])
    if current:
        runs.append(current)
    edits, metadata = [], []
    for run in runs:
        if len(run) < 2:
            continue
        begin, finish = run[0][0], run[-1][2]
        chunks = ['switch (operation) { /* T3512 contiguous pure tests */\n']
        prev = begin
        for a, b, c, ids in run:
            chunks.extend([source[prev:a], '\n'.join('case %s:' % x for x in ids), ' {\n', source[b:c], '\n break;\n}\n'])
            prev = c
        chunks.append('default: break;\n}')
        edits.append((begin, finish, ''.join(chunks)))
        metadata.append({'line': source.count('\n', 0, begin) + 1, 'tests': len(run),
                         'cases': [x for item in run for x in item[3]],
                         'original_sha256': hashlib.sha256(source[begin:finish].encode()).hexdigest()})
    if not edits:
        raise ValueError('No eligible runs (unexpected or transformed input)')
    result = source
    for a, b, value in reversed(edits):
        result = result[:a] + value + result[b:]
    assert result[:anchor] == source[:anchor]
    return result, {'runs': metadata, 'tests': sum(x['tests'] for x in metadata),
                    'case_count': sum(len(x['cases']) for x in metadata),
                    'preamble_bytes': len(source[:anchor].encode()),
                    'preamble_sha256': hashlib.sha256(source[:anchor].encode()).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--receipt', type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error('Output must differ from source')
    raw = args.source.read_bytes()
    result, receipt = transform(raw.decode('utf-8'))
    encoded = result.encode('utf-8')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(encoded)
    receipt.update(source_sha256=hashlib.sha256(raw).hexdigest(), output_sha256=hashlib.sha256(encoded).hexdigest())
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
