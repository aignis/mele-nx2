#!/usr/bin/env python3
"""Bind full ISA scans to frozen 139/140 candidates; do not approve changed link policy."""
import collections
import csv
import datetime
import gzip
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/v/masseffect/me1-sw2')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(4194304), b''):
            h.update(b)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text('utf-8-sig'))


def dump(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + '\n')


def resolve(path):
    return Path(path) if path.startswith('/') else ROOT / path


def main(variant):
    name = '139-no-stack-dmb' if variant == 'stack' else '140-no-corpus-dmb'
    base = ROOT / 'out' / name
    out = base / 'isa-evidence-t1742'
    verification = read(base / 'verification.json')
    recipe_path = ROOT / f'out/barriers133/compose-{variant}.json'
    recipe = read(recipe_path)
    assert sha(recipe_path) == verification['input_recipe']['sha256']
    hashes = {k: sha(resolve(v['path'])) for k, v in verification['artifacts'].items()}
    assert all(hashes[k] == v['sha256'] for k, v in verification['artifacts'].items())
    ctrl = ROOT / 'out/133-savedata-names-prepared'
    ci = read(ctrl / 'isa-final.json')
    assert ci['status'] == 'PASS'
    assert sha(ctrl / '133-savedata-names-ME1-nx2.elf') == ci['hashes']['elf_sha256']
    reference = read(ctrl / 'receipt.json')
    assert sha(ctrl / 'receipt.json') == ci['hashes']['identity_effective_sha256']
    auditor = ROOT / 'out/isa-candidate-runner/templates/audit.py'
    assert sha(auditor) == ci['hashes']['accredited_auditor_sha256']
    scan = read(out / 'full-elf.json')
    elf = resolve(verification['artifacts']['elf_final']['path'])
    assert scan['elf'] == str(elf) and not scan['prohibited']
    assert len(scan['observed_sme_sve']) == 20
    assert all(x[0] in ('__libgcc_arm_za_disable', '__libgcc_arm_tpidr2_save') for x in scan['observed_sme_sve'])
    manifest = read(base / 'base-133-manifest.json')
    command = read(base / 'link-inputs/link-command.json')
    cwd = Path(command['cwd'])
    verified = {}
    for row in manifest['runtime_objects_66']:
        p = cwd / row['name']
        assert sha(p) == row['sha256'] == reference['runtime'][row['name']]
        verified[str(p)] = row['sha256']
    archives = read(resolve(verification['preserved_archives_manifest']))
    assert len(archives) == 14
    for row in archives:
        assert sha(Path(row['original'])) == sha(Path(row['preserved'])) == row['sha256']
        assert reference['effective_archives'][row['original']] == row['sha256']
        verified[row['preserved']] = row['sha256']
    receipts = read(ROOT / recipe['object_package']['transform_receipts_path'])
    assert receipts['global_provenance_pass'] is False
    changed = {x['object']: x for x in receipts['transformed_objects']}
    original_rows = {x['name']: x for x in manifest['corpus_objects_466']}
    expected_rsp = []
    normalize = {}
    for row in manifest['corpus_objects_466']:
        p = row['path']
        if row['name'] in changed:
            entry = changed[row['name']]
            assert entry['original_133_path'] == p
            assert sha(Path(p)) == entry['original_133_sha256'] == row['sha256']
            p = str(ROOT / entry['transformed_path'])
            assert sha(Path(p)) == entry['transformed_sha256']
            normalize[p] = row['path']
        else:
            assert sha(Path(p)) == row['sha256']
        verified[p] = sha(Path(p))
        expected_rsp.append(p)
    assert (base / 'link-inputs/corpus.rsp').read_text().split() == expected_rsp
    linked_map = resolve(verification['artifacts']['map']['path']).read_text()
    loads = [x.strip() for x in linked_map.splitlines() if x.startswith('LOAD ')]
    normalized = ['LOAD ' + normalize.get(x[5:], x[5:]) for x in loads]
    assert len(loads) == 554 and normalized == manifest['load_lines_554']
    text_rows = {}
    for line in linked_map.splitlines():
        match = re.match(r'^ \.text\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+)$', line)
        if match and Path(match[3]).name in original_rows and int(match[2], 16):
            text_rows[Path(match[3]).name] = (int(match[1], 16), int(match[2], 16))
    assert set(text_rows) == set(original_rows)
    blob = elf.read_bytes()
    header = struct.unpack_from('<16sHHIQQQIHHHHHH', blob)
    sections = [struct.unpack_from('<IIQQQQIIQQ', blob, header[6]+i*header[11]) for i in range(header[12])]
    ns = sections[header[13]]
    names = blob[ns[4]:ns[4]+ns[5]]
    text = next(s for s in sections if names[s[0]:names.index(0,s[0])] == b'.text')
    bound = collections.Counter()
    with gzip.open(ROOT / recipe['object_package']['offsets_manifest_path'], 'rt') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            obj = row['object']
            off = int(row['sec_offset_hex'],16)
            address, size = text_rows[obj]
            assert 0 <= off < size and off % 4 == 0
            word = struct.unpack_from('<I', blob, text[4]+address-text[3]+off)[0]
            assert word == int(row['new_word_hex'],16) == 0xd503201f
            bound[obj] += 1
    assert sum(bound.values()) == receipts['total_patched_instructions']
    assert set(bound) == set(changed)
    for n, count in bound.items():
        assert count == changed[n]['patched_count']
    dump(out/'input-hashes.json',verified)
    dump(out/'linked-nop-bindings.json',dict(objects=len(bound),patches=sum(bound.values()),
                                          method='Every authorized section offset mapped to linked object .text; exact A64 NOP confirmed'))
    # Reuse the previously committed raw executable sweep, segment coverage and byte-level guards.
    helper = Path(__file__).parents[1] / 't1707/elf_checks.py'
    context = dict(ELF=elf, OUT=out, audit=scan, struct=struct, collections=collections,
                   dump=dump, subprocess=subprocess, Path=Path)
    exec(compile(helper.read_text(), str(helper), 'exec'), context)
    # Input hashes and LOAD equality do not establish equality of linker reachability policy.
    symbols = context['syms']
    required = ['--wrap=pthread_create', '--wrap=nvIoctl', '--wrap=nvIoctl2']
    missing = [flag for flag in required if not any(flag in arg.split(',') for arg in command['command'])]
    absent_symbols = [s for s in ['__wrap_pthread_create', '__wrap_nvIoctl', '__wrap_nvIoctl2'] if s not in symbols]
    blockers = []
    if missing:
        blockers.append('133 linker flags missing: ' + ', '.join(missing))
    if absent_symbols:
        blockers.append('133 runtime wrappers discarded: ' + ', '.join(absent_symbols))
    final_hashes = {k: sha(resolve(v['path'])) for k, v in verification['artifacts'].items()}
    assert final_hashes == hashes
    result = dict(
        task='T1742 (ISA de barreras enlazadas)', original_request='T1739 (ISA de barreras)',
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='PASS_ISA_ONLY', verdict='PASS_ISA_ONLY', global_pass=False,
        delivery_ready=False if blockers else None, delivery_blockers=blockers,
        hashes_initial=hashes, hashes_final=final_hashes,
        full_elf_audit=scan, full_elf_audit_sha256=sha(out/'full-elf.json'),
        auditor_sha256=sha(auditor), control_isa_sha256=sha(ctrl/'isa-final.json'),
        changed_objects=len(changed), authorized_linked_nops=sum(bound.values()),
        unchanged_runtime_objects=66, unchanged_archives=14, exact_load_order=554,
        changed_object_isa='Independent binary-transform verification plus exact linked NOP binding; whole final ELF separately audited',
        input_manifest=dict(path=str((out/'input-hashes.json').relative_to(ROOT)),sha256=sha(out/'input-hashes.json'),count=len(verified)),
        executable_coverage=context['cov'], segment_coverage=context['seg_cov'], guards=read(out/'guards.json'),
        compilation_receipt=False, global_provenance='PARTIAL_DIAGNOSTIC; inherited objects preserved by hash without full source-to-object proof',
        ordering='NOT_EQUIVALENT_OR_PROVEN_PRIVATE; 140 intentionally weakens shared/fence order',
        boot_risk='Higher than declared until exact 133 link flags restored: nvIoctl/pthread_create wrappers missing. No Horizon validation.',
        tests='T1730 functional/QEMU evidence preserved; no banks rerun or T837 PASS inherited',
        limits=['ISA inspection does not prove memory ordering or stability',
                'Relinking required to restore 133 reachability policy; this audit binds only the listed hashes',
                '133 and 139/140 .text sizes differ by 1088 bytes despite identical ordered LOAD list'],
        candidate_modified=False,candidate_recompiled=False,ftp_used=False,
    )
    dump(base/'isa-final.json', result)
    print(name, 'PASS_ISA_ONLY', 'delivery_blockers=', blockers, flush=True)


if __name__ == '__main__':
    main(sys.argv[1])
