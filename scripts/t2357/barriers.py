"""Insert full CPU barriers at reviewed publication/observation sites; no site discovery.
Input files stay intact. This is a composition tool, not proof of a guest contract.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re


DRAW_CURSOR_ADD = '    mov x16, x12\n    add x16, x16, #16\n    ldr x17, [x28, x16]\n    eor w5, w17, w19\n    adds x17, x17, x19\n    eor w4, w17, w17, lsr #4\n    eor w4, w4, w4, lsr #2\n    eor w4, w4, w4, lsr #1\n    eor w4, w4, #1\n    and w4, w4, #1\n    eor w5, w5, w17\n    ubfx w5, w5, #4, #1\n    stp x16, x30, [sp, #-16]!\n    bl _recomp_guest_context_v2\n    mov x6, x16\n    ldp x16, x30, [sp], #16\n    strb w4, [x6, #0x9c]\n    strb w5, [x6, #0x9d]\n    str x17, [x28, x16]\n'

def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def apply(source, image, plan, evidence):
    require(plan['version'] in (1, 2), 'unsupported plan')
    require(plan['tso'] is False, 'requires checked 4.1 relaxed input')
    require(digest(source) == plan['assembly_sha256'], 'assembly identity')
    require(digest(image) == plan['image_sha256'], 'guest identity')
    require(digest(evidence) == plan['contract_sha256'], 'contract identity')
    contract = json.loads(evidence)
    require(contract['status'] == 'reviewed', 'indeterminate contract blocks composition')
    require(contract['scope'] in ('synthetic', 'ME1'), 'contract scope')
    require(contract['producer_consumer_paths'] and contract['ownership_and_reuse']
            and contract['observation_controls_payload'] and contract['coverage_limits'],
            'missing path/ownership/control/coverage contract')
    if plan['version'] == 2:
        require(all(x['role'] in ('publish', 'observe') for x in plan['sites']), 'invalid role')
    if plan['version'] == 1:
        require(all('publish' in x and 'observe' in x for x in plan['pairs']), 'incomplete pair')
    pairs = plan['pairs'] if plan['version'] == 1 else [dict(id=x['id'], **{x['role']: x}) for x in plan['sites']]
    require(bool(pairs), 'empty coverage')
    text = source.decode('utf-8')
    edits, seen, receipt = [], set(), []
    for pair in pairs:
        require(isinstance(pair['id'], str) and re.fullmatch(r'[A-Za-z0-9_.-]+', pair['id']), 'invalid pair id')
        require(pair['id'] not in seen, 'duplicate pair')
        seen.add(pair['id'])
        require(pair['id'] in contract['pairs'], 'unreviewed pair')
        for role, placement, opcode in [('publish', 'before', 'str'), ('observe', 'after', 'ldr')]:
            if role not in pair:
                continue
            site = pair[role]
            require(site['non_crossing_16byte'] is True, '16-byte crossing/atomicity unproved')
            pc = int(site['pc'], 16)
            raw = bytes.fromhex(site['guest_hex'])
            require(raw and image[pc:pc+len(raw)] == raw, 'guest bytes mismatch')
            marker = re.compile(r'^    // 0x' + format(pc, 'x') + r': [^\n]*\n', re.M)
            hits = list(marker.finditer(text))
            require(len(hits) == 1, 'site absent or ambiguous')
            hit = hits[0]
            tail = text[hit.end():]
            # Never move an observation barrier past a basic-block label or terminator.
            boundary = re.search(r'^(?:    // 0x|[^ \t\n/])', tail, re.M)
            body = tail[:boundary.start()] if boundary else tail
            require(body == site['lowering'], 'lowering identity')
            ops = [line.strip() for line in body.splitlines() if line.strip() and not line.strip().startswith('//')]
            require(bool(ops), 'empty lowering')
            if site.get('kind') == 'draw_cursor_add':
                require(role == 'publish' and pc == 0x8fd777 and raw.hex() == '4901442410',
                        'cursor ADD identity')
                require(body == DRAW_CURSOR_ADD, 'cursor ADD exact lowering')
            else:
                require(all(re.match(r'^(?:mov|movz|movk|add|sub|ldr|ldrb|ldrh|str|strb|strh)\s', op) for op in ops),
                        'control flow, vector, helper, atomic or unknown lowering')
                accesses = [op for op in ops if re.match(r'^(?:ldr|str)', op)]
                require(len(accesses) == 1 and re.match(r'^'+opcode+r'(?:b|h)? [wx][0-9]+,', accesses[0]),
                        'requires one ordinary scalar access matching role')
            pos = hit.end() if placement == 'before' else hit.end()+len(body.rstrip('\n'))+1
            require(pos not in [p for p, _ in edits], 'overlapping site')
            edits.append((pos, '    // T2357 '+pair['id']+' '+role+'\n    dmb ish\n'))
            receipt.append(dict(pair=pair['id'], role=role, pc=site['pc'], placement=placement,
                                guest_hex=site['guest_hex'], lowering_sha256=digest(body.encode())))
    for pos, insertion in sorted(edits, reverse=True):
        text = text[:pos]+insertion+text[pos:]
    return text.encode(), dict(status='PASS_EXPLICIT_SITE_TRANSFORM', scope=contract['scope'],
                              assembly_sha256=digest(source), image_sha256=digest(image),
                              contract_sha256=digest(evidence), plan_sha256=digest(json.dumps(plan, sort_keys=True).encode()),
                              output_sha256=digest(text.encode()), sites=receipt,
                              limits=contract['coverage_limits'])


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ['source', 'image', 'plan', 'contract', 'output', 'receipt']:
        p.add_argument('--'+name, required=True, type=Path)
    a = p.parse_args()
    require(not a.output.exists() and not a.receipt.exists(), 'output already exists')
    require(a.output.resolve() != a.receipt.resolve(), 'output/receipt alias')
    result, receipt = apply(a.source.read_bytes(), a.image.read_bytes(), json.loads(a.plan.read_bytes()), a.contract.read_bytes())
    with a.output.open('xb') as f:
        f.write(result)
    with a.receipt.open('x') as f:
        json.dump(receipt, f, indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
