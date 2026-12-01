#!/usr/bin/env python3
"""Revalidate existing T1730 packages without rebuilding or replacing evidence.

Run inside WSL: python3 .../scripts/t1732/check_packages.py [stack|corpus]
The output is a package handoff, never a compilation or global provenance PASS.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path('/mnt/v/masseffect/me1-sw2')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def check(variant):
    base = ROOT / 'out/barriers133'
    cp = base / f'compose-{variant}.json'
    c = json.loads(cp.read_text())
    p = c['object_package']
    assert c['objects_ready'] and not c['nro_ready'] and not c['ready']
    evidence = {}
    for key in ['transform_receipts', 'offsets_manifest', 'independent_verify',
                'qemu_tests', 'concurrency_litmus']:
        path = ROOT / p[key + '_path']
        digest = sha(path)
        assert digest == p[key + '_sha256'], (key, digest)
        evidence[key] = {'path': str(path.relative_to(ROOT)), 'sha256': digest}
    rec = json.loads((ROOT / p['transform_receipts_path']).read_text())
    assert rec['receipt_kind'] == 'BINARY_TRANSFORM_DMB_TO_NOP_NOT_COMPILE_RECEIPT'
    assert not rec['global_provenance_pass']
    ref = json.loads((ROOT / rec['base_receipt_path']).read_text())
    originals = {Path(k).name: v for k, v in ref['corpus'].items()}
    checked = []
    for group in ['transformed_objects', 'unchanged_corpus_objects']:
        for row in rec[group]:
            assert sha(Path(row['original_133_path'])) == row['original_133_sha256'] == originals[row['object']]
            if group == 'transformed_objects':
                obj = ROOT / row['transformed_path']
                assert obj.stat().st_size == row['bytes']
                assert sha(obj) == row['transformed_sha256']
            checked.append(row['object'])
    assert len(checked) == len(set(checked)) == 466
    ver = json.loads((ROOT / p['independent_verify_path']).read_text())
    assert ver['status'] == 'PASS' and ver['unauthorized_byte_diffs'] == 0
    assert ver['transform_receipts_sha256'] == evidence['transform_receipts']['sha256']
    qemu = json.loads((ROOT / p['qemu_tests_path']).read_text())
    assert qemu['inherited_from_t837'] is False
    assert qemu['stats']['functional_cases_passed'] == 24
    assert qemu['stats']['functional_cases_failed'] == 0
    assert qemu['stats']['mutant_detected'] == 1
    assert qemu['stats']['lse_counter'] == qemu['stats']['lse_expected'] == 8192
    assert qemu['stats']['priv_stack_anomalies'] == qemu['stats']['acqrel_mp_anomalies'] == 0
    limits = [
        'QEMU results are existing T1730 evidence revalidated by hash, not rerun here.',
        '12 real fragments / 24 functional cases per variant are smoke coverage, not the full corpus.',
        'No new 113-case QEMU or 22-case architectural litmus gate is claimed.',
        'QEMU on x86-64 cannot certify ARM weak ordering or Horizon boot/stability.',
        'RBP invariance identifies stack addressing but does not establish non-escape or privacy.',
        'No global source-to-object provenance, NRO approval or expected speedup is claimed.',
    ]
    risk = 'Arranque sin acreditar: escapes de pila pueden hacer compartidos accesos sin DMB.'
    if variant == 'corpus':
        limits += [
            '140 is a weakened-order diagnostic experiment, not TSO equivalence or production-safe.',
            'All corpus DMBs are removed, including slow unaligned accesses and standalone fences.',
            'Supersedes T1730 host_ctx_flag_strb_64910 SAFE_ARCHITECTURALLY claim: exclusivity is UNPROVEN pending the separate 141 ownership proof.',
        ]
        risk = 'Arranque sin acreditar: retirada de orden en memoria compartida, fences y posibles escapes; riesgo mayor que 139.'
    result = dict(
        task='T1732 (Paquetes de barreras nocturnos)', candidate=139 if variant == 'stack' else 140,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        status='OBJECT_PACKAGE_REVALIDATED_PARTIAL_DIAGNOSTIC', objects_ready=True,
        nro_ready=False, global_provenance_pass=False,
        producer_commit='88c956928d6ce5075dbb0cd1c7a3ea357eb49058',
        compose={'path': str(cp.relative_to(ROOT)), 'sha256': sha(cp)},
        objects_checked=len(checked), transformed_objects=rec['transformed_objects_count'],
        dmb_to_nop=rec['total_patched_instructions'], evidence=evidence,
        transformation_correctness='PASS independently byte-verified by T1730; all inputs/outputs hashes rechecked now',
        memory_order_equivalence='NOT_ESTABLISHED', limits=limits, boot_risk=risk,
        next_gates=['133 exact 554 LOAD order/repetitions', 'clean link and check_nro',
                    'linked ISA audit and independent review', 'defensible >=5% expected gain before FTP'],
    )
    dest = base / variant / 'handoff-t1732.json'
    assert not dest.exists(), 'Preserve existing handoff; choose a new output name before rerunning'
    dest.write_text(json.dumps(result, indent=2) + '\n')
    print(variant, 'objects_ready=true', result['transformed_objects'], 'objects', result['dmb_to_nop'], 'DMB->NOP', sha(dest), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('variant', choices=['stack', 'corpus'])
    check(parser.parse_args().variant)
