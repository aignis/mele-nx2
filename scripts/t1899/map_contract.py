"""Read-only, isolated site159 R1-R5 model. Never emits ASM or an object.

Run in Ubuntu: python3 <this script> --root /mnt/v/masseffect/me1-sw2
Outputs: out/night-20261201/tso-site159-contract/{contract,mapping}.json
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sx(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value


def branch(word, pc):
    if word & 0x7c000000 == 0x14000000:
        return pc + 4 * sx(word & 0x3ffffff, 26), 26, 0, 0x3ffffff
    if word & 0xff000010 == 0x54000000 or word & 0x7e000000 == 0x34000000:
        return pc + 4 * sx((word >> 5) & 0x7ffff, 19), 19, 5, 0xffffe0
    if word & 0x7e000000 == 0x36000000:
        return pc + 4 * sx((word >> 5) & 0x3fff, 14), 14, 5, 0x7ffe0
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', type=Path, required=True)
    args = ap.parse_args()
    root = args.root
    night = root / 'out/night-20261201'
    dest = night / 'tso-site159-contract'
    read = lambda p: json.loads(p.read_text())
    site = read(night / 'tso-fallthrough-real-site.json')
    prior = read(night / 'tso-fallthrough-real-object/verification.json')
    ec = read(night / 'tso-fallthrough-entry-fault-contract.json')
    invpath = night / 'tso-fallthrough-real-site/inventory.json'
    inv = read(invpath)
    # Validate upstream receipts and all evidence actually reused, including handlers.
    inputs = {}
    for manifest in (site, ec, prior):
        for field in ('inputs', 'evidence', 'corroborating_source_bindings'):
            for rel, expected in manifest.get(field, {}).items():
                assert sha(root / rel) == expected, rel
                inputs[rel] = expected
    for rel in ('tso-fallthrough-real-site.json', 'tso-fallthrough-entry-fault-contract.json',
                'tso-fallthrough-real-object/verification.json'):
        inputs[str((night / rel).relative_to(root))] = sha(night / rel)
    assert prior['activation_allowed'] is False and ec['activation_allowed'] is False
    source, obj = (Path(site['identity'][k]) for k in ('source', 'object'))
    assert sha(source) == site['identity']['source_sha256']
    assert sha(obj) == site['identity']['object_sha256']
    # Reuse only the frozen ELF reader, not the analysis main body.
    parser = night / 'tso-fallthrough-real-site/analyze.py'
    ns = {}
    exec(parser.read_text().split('src=Path(')[0], ns)
    elf = ns['ELF'](obj)
    text = elf.data(elf.names.index('.text'))
    ops = inv['operations']
    opby = {x['offset']: x for x in ops}
    start, end, base = (inv[k] for k in ('start', 'end', 'base'))
    t = next(x['offset'] for x in ops if x['text'] == 'tbz x7, #4, L_tso_ok_159')
    assert [opby[t + k]['text'] for k in range(0, 28, 4)] == [
        'tbz x7, #4, L_tso_ok_159', 'ldr w15, [x28, x16]', 'dmb ishld',
        'b L_tso_done_159', 'add x7, x28, x16', 'ldapr w15, [x7]', 'mov w13, w15']
    assert [opby[t - k]['text'] for k in (12, 8, 4)] == [
        'mov x16, x24', 'add x7, x16, #3', 'eor x7, x7, x16']
    lines = source.read_text().splitlines()
    i = opby[t]['line'] - 1
    assert any('0x5fc611: MOV R15L, [RDI]' in s for s in lines[i-6:i])
    for x in ops:
        assert struct.unpack_from('<I', text, x['offset'])[0] == x['word']
        assert lines[x['line'] - 1].split('//')[0].strip() == x['text']
    symbols = {x['name']: x for x in elf.symbols}
    for x in inv['labels']:
        assert symbols[x['name']]['value'] == x['offset']
        assert lines[x['line'] - 1].strip() == x['name'] + ':'
    assert opby[end-4]['text'] == 'ret'
    assert next(s.strip() for s in lines[opby[end-4]['line']:] if s.strip()) == '.globl _fn_0x5fcc70'
    # Disjoint model relative to frozen133, not a second rewrite of T1885 output.
    slow, join = end - 12, t + 12
    mapping = {p: p if p <= t else slow + p - (t+4) if p <= t+12 else p-12
               for p in range(start, end, 4)}
    assert set(mapping.values()) == set(mapping)
    def mp(p):
        if p % 4:
            raise ValueError('unaligned PC')
        return mapping[p] if start <= p < end else p
    labels = [dict(label=x['name'], old_offset=x['offset'], candidate_offset=mp(x['offset']))
              for x in inv['labels']]
    edges = []
    reloc_offsets = {x['offset'] for x in inv['relocations']}
    for x in ops:
        p, w = x['offset'], x['word']
        b = branch(w, p)
        if not b or p in reloc_offsets:
            continue
        oldtarget, bits, shift, mask = b
        target = slow if p == t else mp(oldtarget)
        delta = target - mp(p)
        assert delta % 4 == 0 and -(1 << (bits-1)) <= delta//4 < (1 << (bits-1))
        nw = (w & ~mask) | (((delta//4) & ((1 << bits)-1)) << shift)
        if p == t:
            nw ^= 0x01000000
        assert branch(nw, mp(p))[0] == target
        assert (w & ~mask) ^ (nw & ~mask) == (0x01000000 if p == t else 0)
        assert target in {mp(p) for p in opby}, (x, target)
        edges.append(dict(old_offset=p, candidate_offset=mp(p), old_target=oldtarget,
                          candidate_target=target, expected_word=hex(nw), emitted=False))
    # Verify both memory primitives retain 32-bit Rt=15 from the original words.
    assert opby[t+4]['word'] & 31 == 15 and opby[t+20]['word'] & 31 == 15
    assert opby[t+4]['word'] >> 30 == 2 and opby[t+20]['word'] >> 30 == 2
    fallthroughs = []
    for x in ops:
        p = x['offset']
        if x['text'].split()[0] in ('b', 'br', 'ret'):
            continue
        # Invert the test: new taken edge selects original slow path;
        # new fallthrough selects original fast path. All others stay adjacent.
        successor = t+16 if p == t else p+4
        assert mp(p)+4 == mp(successor), (x, successor)
        fallthroughs.append(dict(old_offset=p, candidate_offset=mp(p),
                                 candidate_successor=mp(successor)))
    assert mp(t+4) == slow and mp(t+20)+4 == join
    assert mp(t+24) == join and mp(end-4) == slow-4
    relocs = []
    continuations = []
    descriptors = []
    for r in inv['relocations']:
        p = r['offset']
        relocs.append(dict(r, candidate_offset=mp(p), candidate_symbol_value=mp(r['symbol_value'])))
        if r['type'] != 283:
            assert r['type'] == 282
            continue
        lr = p + 4
        resume = lr + (16 if r['symbol'] == 'pf_bridge' else 0)
        assert mp(lr) == mp(p)+4 and mp(resume) == mp(lr) + resume-lr
        row = dict(callee=r['symbol'], old_call=p, candidate_call=mp(p), old_lr=lr,
                   candidate_lr=mp(lr), old_resume=resume, candidate_resume=mp(resume))
        continuations.append(row)
        if r['symbol'] == 'pf_bridge':
            data = [x for x in inv['directives'] if lr <= x['offset'] < resume]
            assert len(data) == 2 and [x['text'].split()[0] for x in data] == ['.word', '.quad']
            assert all(mp(x['offset'])-mp(lr) == x['offset']-lr for x in data)
            descriptors.append(dict(row, directives=data, bytes_sha256=hashlib.sha256(text[lr:resume]).hexdigest()))
    assert len(continuations) == 119 and len(descriptors) == 4
    entries = read(night / 'tso-fallthrough-entry-fault-contract/elf-entry-scan.json')
    loader = read(night / 'tso-fallthrough-entry-fault-contract/loader-relocation-contract.json')
    assert all(int(x['host_pc'],16) == base+start for x in entries['dispatch_rows'])
    assert all(int(x['target'],16) == base+start for x in entries['external_direct_branches'] + entries['nonexec_aligned_pointers'])
    assert mp(start) == start and all(x['relr_relocated'] for x in loader['function_pointer_locations'])
    # Fault PC attribution excludes inline data and rejects misalignment and unknown PCs.
    inverse = {mp(x['offset']): x for x in ops}
    def lookup(pc):
        if pc % 4:
            raise ValueError('unaligned PC')
        return inverse[pc]
    rejected = 0
    for pc in inverse:
        try:
            lookup(pc+2)
        except ValueError:
            rejected += 1
        else:
            raise AssertionError('PC+2 accepted')
    for pc in [end, start-4] + [mp(x['offset']) for x in inv['directives'] if x['text'].startswith(('.quad ', '.word '))]:
        try:
            lookup(pc)
        except KeyError:
            pass
        else:
            raise AssertionError('non-operation PC accepted')
    pilot = {int(k,16): int(v,16) for k,v in inv['candidate_instruction_offset_map'].items()}
    diffs = [dict(old_offset=p, pilot157_offset=pilot[p], site159_offset=mp(p))
             for p in mapping if pilot[p] != mp(p)]
    symbol_map = [dict(x, candidate_value=mp(x['value'])) for x in inv['all_section_symbols']]
    operation_map = [dict(old_offset=x['offset'], candidate_offset=mp(x['offset']),
                          old_pc=hex(base+x['offset']), candidate_pc=hex(base+mp(x['offset'])),
                          operation=x['text']) for x in ops]
    outmap = dict(base=hex(base), labels=labels, operation_map=operation_map,
                  static_edges=edges, fallthroughs=fallthroughs, symbols=symbol_map,
                  relocations=relocs, native_continuations=continuations,
                  profiler_descriptors=descriptors, differences_from_pilot157=diffs,
                  offset_map={hex(p):hex(q) for p,q in mapping.items()})
    dest.mkdir(parents=True, exist_ok=True)
    (dest/'mapping.json').write_text(json.dumps(outmap, indent=2)+'\n')
    obligations = [
        dict(id='R1', result='MAPPED_NOT_EMITTED', labels=len(labels), operations=len(ops),
             relocations=len(relocs), direct_edges=len(edges),
             rule='Labels follow original operations; invert only test159, move slow triple after final RET; reencode every affected static branch and relocation. Total size delta zero.'),
        dict(id='R2', result='REUSED_EFFECTIVE_COLD_START_ENTRY_CONTRACT', evidence=entries,
             loader=loader, rule='Global entry unchanged; four external BLs and sole table pointer retain entry. Regenerate link relocations; new-image caches only.'),
        dict(id='R3', result='MAPPED_NOT_EMITTED', native_call_producers=len(continuations),
             descriptors=len(descriptors), rule='All BL/LR/resume and four inline 16-byte descriptors move together. No call/yield in selected diamond. Same-image stacks/ThreadCtx only; CFI absent in frozen object/function.'),
        dict(id='R4', result='REUSED_TERMINAL_HANDLER_WITH_NEW_ATTRIBUTION_MAP',
             moved_loads=[operation_map[ops.index(opby[t+k])] for k in (4,20)],
             rule=ec['fault']['diagnostic_obligation'], handler=ec['fault']['libnx_redirection'],
             limit='Accepted effective custom handler terminal; debug/rejected handler path not certified as guest recovery. Raw PC/LR differ; no address masking.'),
        dict(id='R5', result='REUSED_PLATFORM_CONTRACT_ONLY',
             rule=ec['fault']['resume'], image_lifetime=ec['image_lifetime'])]
    contract = dict(task='T1899', utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='PASS_SITE159_R1_R5_MODEL_BOUNDED', global_pass=False, activation_allowed=False,
        identity=site['identity'], site=dict(label='L_tso_ok_159', guest_pc='0x5fc611',
            destination='w15', width_bytes=4, address='x28+x16; x16=x24 (guest RDI)',
            old_test_offset=hex(t), candidate_slow_offset=hex(slow), candidate_join_offset=hex(join),
            old_ok_offset=hex(t+16), candidate_ok_offset=hex(mp(t+16)), size_delta=0,
            fast=['add x7, x28, x16','ldapr w15, [x7]'],
            slow=['ldr w15, [x28, x16]','dmb ishld','b L_tso_done_159'],
            predicate='x7=(x16+3)^x16; bit4=0 fast, bit4=1 slow',
            state='Preserve NZCV; w15 write zero-extends x15; x7 remains predicate on slow, host address on fast; no added calls or memory primitives.'),
        base='Original frozen133 code_125.o, NOT the T1885 candidate; pilot157 and all other sites unchanged.',
        obligations=obligations, inputs=inputs,
        differences=dict(pilot='load32 w25 at guest0x5fc5da, x16=x24+16, site157',
            selected='load32 w15 at guest0x5fc611, x16=x24, site159',
            map='Do not reuse inventory candidate_instruction_offset_map or T1885 emitted map; delete/append only site159 slow triple. Earlier calls/descriptors before159 stay fixed.',
            word_offsets_differing_from_pilot=len(diffs),
            calls_before_site159_unchanged=sum(x['old_call'] < t for x in continuations),
            labels_before_site159_unchanged=sum(x['old_offset'] <= t for x in labels),
            displacement_to_slow=slow-t, displacement_back=join-(slow+8),
            cumulative='Composition with site157 not analyzed or authorized.'),
        validation=dict(source_and_object_hash_verified=True, upstream_evidence_hashes=len(inputs),
            word_map_bijective=True, branch_ranges_and_roundtrip=True, all_original_words_bound=True,
            fallthroughs_verified=len(fallthroughs),
            PC_plus_2_rejections=rejected, inline_data_and_outside_PCs_rejected=True,
            mapping_sha256=sha(dest/'mapping.json'), checker_sha256=sha(__file__),
            execution='Static Python model checks only; no ASM generation, assembly, linking, QEMU, NRO or FTP.'),
        remaining=['Future authorization required to emit single-site object and independently decode every edge, label, relocation, continuation and descriptor.',
            'Future link requires candidate-base rebasing and effective entry/handler identity check; no production activation.',
            'Historical source-to-object receipt absent. No exhaustive computed-pointer graph, kernel audit, corpus-wide approval, physical ordering or performance claim.'],
        free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']})
    (dest/'contract.json').write_text(json.dumps(contract, indent=2)+'\n')
    print(json.dumps(dict(status=contract['status'], site=contract['site'],
                          counts=dict(labels=len(labels), operations=len(ops), edges=len(edges),
                                      calls=len(continuations), descriptors=len(descriptors)),
                          activation_allowed=False)))


if __name__ == '__main__':
    main()
