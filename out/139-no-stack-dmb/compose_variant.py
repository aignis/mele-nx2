#!/usr/bin/env python3
"""T1731: Strict variant composer & transformation-receipt verifier for 139 (stack DMB) and 140 (corpus DMB) on 133 exact."""
import csv, gzip, collections
import argparse, datetime, hashlib, json, os, pathlib, shutil, struct, subprocess, sys

os.environ['DEVKITPRO'] = '/opt/devkitpro'

VALID_DMB_WORDS = {0xd50339bf, 0xd5033bbf, 0xd5033abf}
NOP_WORD = 0xd503201f

def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

def verify_transformed_object(orig_path, patched_path, want_orig_sha, want_after_sha, offsets):
    orig = pathlib.Path(orig_path).read_bytes()
    patched = pathlib.Path(patched_path).read_bytes()
    got_orig = hashlib.sha256(orig).hexdigest()
    got_after = hashlib.sha256(patched).hexdigest()
    assert got_orig == want_orig_sha, f'orig sha mismatch: {orig_path}'
    assert got_after == want_after_sha, f'patched sha mismatch: {patched_path}'
    assert len(orig) == len(patched), f'size changed: {orig_path} ({len(orig)} vs {len(patched)})'
    off_set = set(int(o) for o in offsets)
    assert len(off_set) == len(offsets), f'duplicate offsets in receipt for {orig_path}'
    # Check every declared offset is DMB -> NOP
    for off in sorted(off_set):
        assert off % 4 == 0 and off + 4 <= len(orig), f'invalid offset {off}'
        w_before = struct.unpack_from('<I', orig, off)[0]
        w_after = struct.unpack_from('<I', patched, off)[0]
        assert w_before in VALID_DMB_WORDS, f'offset {off} not DMB: 0x{w_before:08x}'
        assert w_after == NOP_WORD, f'offset {off} not NOP: 0x{w_after:08x}'
    # Check NO bytes outside declared offsets changed
    mut = bytearray(orig)
    for off in off_set:
        struct.pack_into('<I', mut, off, NOP_WORD)
    assert bytes(mut) == patched, f'unexpected byte diff outside declared offsets in {patched_path}'
    return len(off_set)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True, help='Variant output dir (out/139-no-stack-dmb or out/140-no-corpus-dmb)')
    ap.add_argument('--check-only', action='store_true', help='Verify preflight and recipe gates without linking')
    args = ap.parse_args()

    od = pathlib.Path(args.dir).resolve()
    preflight = json.loads((od / 'preflight.json').read_text('utf-8-sig'))
    manifest = json.loads((od / 'base-133-manifest.json').read_text('utf-8-sig'))

    repo_root = pathlib.Path('/mnt/v/masseffect/me1-sw2')
    recipe_path = repo_root / preflight['input_recipe']['path']
    recipe = json.loads(recipe_path.read_text('utf-8-sig'))

    assert recipe.get('variant_id') == preflight['variant_id'], 'Variant ID mismatch (never combine variants)'
    assert not recipe.get('combined_with_corpus_variant', False), 'Combined variant forbidden'
    assert not recipe.get('combined_with_stack_variant', False), 'Combined variant forbidden'

    if not recipe.get('objects_ready', False):
        print(f"WAITING: {recipe_path} has objects_ready={recipe.get('objects_ready')} ready={recipe.get('ready')}")
        sys.exit(2)

    pkg = recipe['object_package']
    frozen = {}
    for key in ['transform_receipts', 'offsets_manifest', 'independent_verify', 'qemu_tests', 'concurrency_litmus']:
        path = repo_root / pkg[key + '_path']
        assert sha256_file(path) == pkg[key + '_sha256'], f'Package hash mismatch: {path}'
        frozen[key] = {'path': str(path), 'sha256': sha256_file(path)}
    receipts = json.loads((repo_root / pkg['transform_receipts_path']).read_text('utf-8-sig'))
    qemu = json.loads((repo_root / pkg['qemu_tests_path']).read_text('utf-8-sig'))
    order = json.loads((repo_root / pkg['concurrency_litmus_path']).read_text('utf-8-sig'))
    verify = json.loads((repo_root / pkg['independent_verify_path']).read_text('utf-8-sig'))
    assert qemu['variant_id'] == recipe['variant_id'] == order['variant_id'] == receipts['variant_id']
    assert qemu['stats']['functional_cases_failed'] == 0 and qemu['stats']['mutant_detected'] == 1
    assert qemu['status'] == 'PASS_FUNCTIONAL_QEMU_SINGLE_AND_MT_SMOKE'
    assert order['gate_verdict'].startswith('PASS_OBJECT_PACKAGE_WITH_DOCUMENTED_')
    assert all(v['status'] == 'PASS' for v in order['qemu_mt_checks'].values())
    e1_gates = {'qemu': qemu, 'ordering': order, 'independent_verify': verify, 'frozen_package': frozen}
    offsets_by_name = collections.defaultdict(list)
    with gzip.open(repo_root / pkg['offsets_manifest_path'], 'rt') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            assert int(row['old_word_hex'],16) in VALID_DMB_WORDS
            assert int(row['new_word_hex'],16) == NOP_WORD
            offsets_by_name[row['object']].append(int(row['file_offset_hex'],16))
    base_corpus_by_name = {c['name']: c for c in manifest['corpus_objects_466']}
    patched_entries = []
    for entry in receipts['transformed_objects']:
        name = entry['object']
        assert entry['original_133_path'] == base_corpus_by_name[name]['path']
        assert entry['original_133_sha256'] == base_corpus_by_name[name]['sha256']
        assert len(offsets_by_name[name]) == entry['patched_count']
        patched_entries.append({'name': name, 'patched_path': entry['transformed_path'], 'offsets': offsets_by_name[name], 'sha256_after': entry['transformed_sha256']})
    assert len(patched_entries) == pkg['transformed_objects_count']
    if args.check_only:
        print('CHECK_ONLY_READY=PASS')
        return

    subst_map = {}
    total_nops = 0
    for item in patched_entries:
        name = item['name'] if 'name' in item else pathlib.Path(item['patched_path']).name
        assert name in base_corpus_by_name, f'Unknown corpus object {name}'
        base_entry = base_corpus_by_name[name]
        p_path = pathlib.Path(item['patched_path'])
        if not p_path.is_absolute():
            p_path = repo_root / p_path
        receipt_p = pathlib.Path(item['receipt']) if 'receipt' in item else None
        if receipt_p and not receipt_p.is_absolute():
            receipt_p = repo_root / receipt_p
        rec_data = json.loads(receipt_p.read_text('utf-8-sig')) if receipt_p else item
        offsets = rec_data.get('offsets') or rec_data.get('file_offsets') or []
        want_after = rec_data.get('after_sha256') or rec_data.get('sha256_after') or item.get('sha256_after')
        nops = verify_transformed_object(base_entry['path'], p_path, base_entry['sha256'], want_after, offsets)
        total_nops += nops
        subst_map[base_entry['path']] = str(p_path)

    assert total_nops == pkg['total_patched_instructions']
    print(f'TRANSFORMATION_RECEIPTS=PASS objects={len(subst_map)} total_dmb_to_nop={total_nops}', flush=True)

    # Stage durable link-inputs
    target = pathlib.Path(preflight['target_nro']).stem
    li = od / 'link-inputs'
    li.mkdir(parents=True, exist_ok=True)
    rsp_lines = [subst_map.get(c['path'], c['path']) for c in manifest['corpus_objects_466']]
    rsp_path = li / 'corpus.rsp'
    rsp_path.write_text('\n'.join(rsp_lines) + '\n')

    # Stage exact 66 runtime .o files in /tmp/me1-build/<target>
    tmp_dir = pathlib.Path('/tmp/me1-build') / (target + '-t1744')
    assert not tmp_dir.exists(), f'Preserve existing inputs: {tmp_dir}'
    tmp_dir.mkdir(parents=True, exist_ok=True)
    rt_order = []
    for r in manifest['runtime_objects_66']:
        assert sha256_file(r['path']) == r['sha256'], f"Runtime drift: {r['name']}"
        shutil.copy2(r['path'], tmp_dir / r['name'])
        rt_order.append(r['name'])

    # Verify all 14 archives unchanged
    for ap, want in manifest['effective_archives_14'].items():
        assert sha256_file(ap) == want, f'Archive drift: {ap}'

    b_dir = pathlib.Path('/mnt/v/masseffect/build') / (target + '-t1744')
    b_dir.mkdir(parents=True, exist_ok=True)
    elf_raw = b_dir / (target + '.elf')
    elf_final = b_dir / (target + '-nx2.elf')
    map_file = b_dir / (target + '.map')
    nacp_file = b_dir / (target + '.nacp')
    nro_file = b_dir / (target + '.nro')

    tpl = manifest['exact_link_template']
    link_cmd = [
        tpl['gxx'], *tpl['flags'], '-Wl,--wrap=pthread_create', '-Wl,--wrap=nvIoctl,--wrap=nvIoctl2', f'-Wl,-Map,{map_file}',
        f'@{rsp_path}',
        '-Wl,--whole-archive', '/home/icasula/e2-t1214-profiler/out/t1214/off/libguest_profiler_switch.a', '-Wl,--no-whole-archive',
        *rt_order,
        '-L/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/driver/lib',
        '-L/opt/devkitpro/portlibs/switch2/lib',
        '-L/opt/devkitpro/libounce/lib',
        '-L/opt/devkitpro/libnx/lib',
        '-Wl,--undefined=_Unwind_RaiseException',
        '/mnt/v/masseffect/me1-sw2/out/t1417-unwinder-nosve/libgcc.a',
        '-Wl,--whole-archive', '/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a', '-Wl,--no-whole-archive',
        '-lkaihen', '-lvulkan', '-lnx',
        '-o', str(elf_raw),
    ]
    (li / 'link-command.json').write_text(json.dumps({'cwd': str(tmp_dir), 'command': link_cmd}, indent=2))
    subprocess.check_call(link_cmd, cwd=tmp_dir)

    # Exact ordered 554 LOAD comparison (including duplicates, normalizing ONLY substituted corpus paths)
    l133 = manifest['load_lines_554']
    lnew = [l.strip() for l in map_file.read_text('utf-8-sig', errors='replace').splitlines() if l.startswith('LOAD ')]
    rev_subst = {v: k for k, v in subst_map.items()}
    def norm_load(line):
        p = line[5:].strip()
        return 'LOAD ' + rev_subst.get(p, p)
    lnew_norm = [norm_load(x) for x in lnew]
    assert len(lnew) == 554 and lnew_norm == l133, f'LOAD order mismatch: {len(lnew)} vs 554'
    (od / 'load-order-comparison.json').write_text(json.dumps({
        'status': 'PASS',
        'method': 'full_ordered_list_equality_including_duplicates',
        'normalization': 'only substituted corpus .o paths mapped back to 133 originals',
        'load_count_133': 554,
        'load_count_new': len(lnew),
        'exact_ordered_match': True,
        'substituted_corpus_objects': len(subst_map),
    }, indent=2))

    # Patch libgcc, build NACP & NRO, run check_nro
    subprocess.check_call(['python3', str(repo_root / 'scripts/patch_replay_libgcc.py'), str(elf_raw), str(elf_final)])
    subprocess.check_call(['/opt/devkitpro/tools/bin/nacptool', '--create', 'me1-sw2 full lifted corpus', 'me1-sw2', '1.0', str(nacp_file)])
    subprocess.check_call(['/opt/devkitpro/tools/bin/elf2nro', str(elf_final), str(nro_file), f'--nacp={nacp_file}'])
    chk = subprocess.run(['python3', str(repo_root / 'scripts/check_nro.py'), str(nro_file), str(elf_final)], capture_output=True, text=True)
    (od / 'check_nro.log').write_text(chk.stdout + chk.stderr)
    assert chk.returncode == 0, chk.stdout + chk.stderr

    # Promote canonical artifacts
    artifacts = {}
    for k, src in [('nro', nro_file), ('elf_raw', elf_raw), ('elf_final', elf_final), ('map', map_file), ('nacp', nacp_file)]:
        dst = od / src.name
        shutil.copy2(src, dst)
        artifacts[k] = {'path': str(dst.relative_to(repo_root)), 'sha256': sha256_file(dst), 'bytes': dst.stat().st_size}

    # Preserve all linked runtime inputs; no deletion permitted.
    (od / 'verification.json').write_text(json.dumps({
        'task': 'T1744',
        'variant_id': preflight['variant_id'],
        'status': 'READY_FOR_PARALLEL_REVIEW_AND_ISA',
        'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'artifacts': artifacts,
        'transformed_corpus_objects': len(subst_map),
        'total_dmb_to_nop': total_nops,
        'checks': {
            'transformation_receipts': 'PASS',
            'exact_133_load_order_554': 'PASS',
            'clean_link': 'PASS',
            'check_nro': 'PASS',
            'e1_validation_incorporated': e1_gates,
            'provenance': 'PARTIAL_TRANSFORMATION_RECEIPT_PLUS_INHERITED_HASH',
        },
        'delivery_classification': 'PARTIAL_DIAGNOSTIC',
        'startup_risk': 'Unmeasured on Horizon; stack escape ordering risk' if 'stack' in preflight['variant_id'] else 'Unmeasured on Horizon; weakened unaligned/shared/fence ordering',
        'gates': {'review': 'PENDING', 'isa': 'PENDING', 'ftp': False},
    }, indent=2))
    print('COMPOSE_VARIANT=PASS', artifacts['nro']['sha256'])

if __name__ == '__main__':
    main()
