#!/usr/bin/env python3
"""Incremental ISA and variant-flag audit for build_nro manifests.

Compares a new configured-inputs.json against an optional reference manifest:
  * checks every unit against the reference by whole-object sha256 and
    non-debug/executable section hashes;
  * requires differing units to fall within EXPECTED_DIFFERS (plus DECL_ONLY
    header consumers);
  * checks forbidden AArch64 mnemonics (SME/SVE/MTE/BF16/I8MM/FlagM2/FRINTTS);
  * verifies variant flags (async, early flip, present trace) appear only in
    the intended units, with PRESENT_TRACE asserted according to --trace.
"""
import argparse
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
from pathlib import Path

DEFAULT_OD = os.environ.get('OBJDUMP', '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump')
DEFAULT_NM = os.environ.get('NM', '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm')

ROLE = {'lift_async_present_off.o': 'lift_async_present_on.o'}

EXPECTED_DIFFERS = {
    'backend.cpp.o': 'CpProf + present_at/generation + present trace paths',
    'lift_async_present_on.o': 'watermark + watchdog + present trace',
    'lift_videoout.o': 'early flip flag + admission watermark + watchdog + present trace',
    'runtime_lift.o': 'PC sampler + no_present_10s watchdog dump under PRESENT_TRACE',
    'lift_render_job.o': 'job tail field + lift_render_flip_at_gen',
    'lift_videocore_bridge.o': 'lift_vc_present_at call',
    'lift_videocore_stubs.o': 'weak lift_vc_present_at/generation stubs',
    'lift_nro_io.o': 'session profile append used by CpProf',
    'src__video_core__amdgpu__liverpool.cpp.o': 'CpProf scopes',
    'src__video_core__buffer_cache__buffer_cache.cpp.o': 'CpProf scopes',
    'src__video_core__texture_cache__texture_cache.cpp.o': 'CpProf scopes',
    'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o': 'CpProf scopes',
    'src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o': 'CpProf scopes',
    'src__video_core__renderer_vulkan__vk_scheduler.cpp.o': 'CpProf scopes',
    'src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o': 'CpProf scopes',
    'src__video_core__texture_cache__tile_manager.cpp.o': 'PRESENT_TRACE=1 flag only',
}

DECL_ONLY = {
    'lift_dispatch.o': 'includes lift_videocore_abi.h (new prototypes only)',
    'lift_fast_libc.o': 'includes lift_videocore_abi.h (new prototypes only)',
    'lift_heap.o': 'includes lift_videocore_abi.h (new prototypes only)',
}

FORBIDDEN = re.compile(
    r'^(axflag|xaflag|bfdot|bfcvt|bfmmla|smmla|ummla|usmmla|'
    r'frint32x|frint32z|frint64x|frint64z|irg|addg|subg|stg|ldg|'
    r'smstart|smstop|ptrue|whilelo)$'
)
PLUS_ARGS = ('add z', 'ld1w z')
BUILD_ROOT = re.compile(rb'/home/[^/]+/[^/]+/[^/]+')


def load_manifest(path):
    with open(path, 'r', encoding='utf-8') as f:
        return {u['name']: u for u in json.load(f)['units']}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def sections(path):
    data = Path(path).read_bytes()
    e_shoff, = struct.unpack_from('<Q', data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', data, 0x3a)
    sh = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        sh.append(struct.unpack_from('<IIQQQQIIQQ', data, off))
    stroff = sh[e_shstrndx][4]
    out = {}
    for name, typ, flags, addr, offset, size, link, info, align, entsize in sh:
        end = data.index(b'\0', stroff + name)
        sname = data[stroff + name:end].decode()
        body = b'' if typ == 8 else data[offset:offset + size]
        body = BUILD_ROOT.sub(b'BUILDROOT', body)
        out[sname] = (typ, flags, hashlib.sha256(body).hexdigest())
    return out


def syms(nm_bin, path, undef):
    out = subprocess.check_output(
        [nm_bin] + (['-u'] if undef else ['--defined-only']) + [path],
        text=True, errors='replace'
    )
    return {line.split()[-1] for line in out.splitlines() if line.split()}


def forbidden(od_bin, path):
    try:
        out = subprocess.check_output([od_bin, '-d', path], text=True, errors='replace')
    except subprocess.CalledProcessError:
        return ['<objdump failed>']
    hits = []
    for line in out.splitlines():
        m = re.match(r'^\s*[0-9a-f]+:\s+[0-9a-f]+\s+([a-z][a-z0-9.]*)', line)
        if not m:
            continue
        mn = m.group(1)
        if FORBIDDEN.match(mn) or any(p in line.split('\t')[-1] for p in PLUS_ARGS):
            hits.append(mn)
    return sorted(set(hits))


def unit_flags(u):
    flags = [a for a in u.get('command', []) if a.startswith('-D')]
    paths = [a[2:] for a in u.get('command', []) if a.startswith('-I')]
    return set(flags), paths


def check_variant_flags(new, trace_mode, early_mode):
    fails = []
    early = sorted(n for n, u in new.items() if '-DLIFT_EXPERIMENT_ASYNC_EARLY_FLIP=1' in unit_flags(u)[0])
    trace = sorted(n for n, u in new.items() if '-DLIFT_PRESENT_TRACE=1' in unit_flags(u)[0])
    async_on = sorted(n for n, u in new.items() if '-DLIFT_EXPERIMENT_ASYNC_PRESENT=1' in unit_flags(u)[0])

    if early_mode == 'on' and early != ['lift_videoout.o']:
        fails.append(('flags', 'EARLY_FLIP=1 units: ' + repr(early)))
    elif early_mode == 'off' and early != []:
        fails.append(('flags', 'EARLY_FLIP=1 units: ' + repr(early)))
    elif early_mode is None and not (set(early) <= {'lift_videoout.o'}):
        fails.append(('flags', 'EARLY_FLIP=1 units: ' + repr(early)))

    async_unit = 'lift_async_present_on.o' if 'lift_async_present_on.o' in new else 'lift_async_present_off.o'
    expected_trace = sorted([async_unit, 'backend.cpp.o', 'lift_videoout.o', 'runtime_lift.o', 'src__video_core__texture_cache__tile_manager.cpp.o'])
    if trace_mode == 'on' and trace != expected_trace:
        fails.append(('flags', 'PRESENT_TRACE=1 units: ' + repr(trace) + ' expected: ' + repr(expected_trace)))
    elif trace_mode == 'off' and trace != []:
        fails.append(('flags', 'PRESENT_TRACE=1 units: ' + repr(trace) + ' expected: []'))
    elif trace_mode is None and trace not in ([], expected_trace):
        fails.append(('flags', 'PRESENT_TRACE=1 units: ' + repr(trace)))

    expected_async = [async_unit]
    if async_on != expected_async:
        fails.append(('flags', 'ASYNC_PRESENT=1 units: ' + repr(async_on)))

    return fails, {'early_flip': early, 'present_trace': trace, 'async_present': async_on}


def main():
    ap = argparse.ArgumentParser(description='Incremental ISA and variant-flag audit')
    ap.add_argument('new_manifest', help='Path to new configured-inputs.json')
    ap.add_argument('ref_manifest_pos', nargs='?', help='Optional path to reference configured-inputs.json')
    ap.add_argument('--ref', dest='ref_manifest_opt', help='Optional path to reference configured-inputs.json')
    ap.add_argument('--out', help='Optional output JSON path')
    ap.add_argument('--trace', choices=('on', 'off'), default=None, help='Assert PRESENT_TRACE=1 state')
    ap.add_argument('--early-flip', choices=('on', 'off'), default=None, help='Assert EARLY_FLIP=1 state')
    ap.add_argument('--objdump', default=DEFAULT_OD, help='Path to aarch64 objdump')
    ap.add_argument('--nm', default=DEFAULT_NM, help='Path to aarch64 nm')
    args = ap.parse_args()

    ref_path = args.ref_manifest_opt or args.ref_manifest_pos
    new = load_manifest(args.new_manifest)
    ref = load_manifest(ref_path) if ref_path else None
    inv_role = {v: k for k, v in ROLE.items()}

    same, differs, fails, warnings = [], [], [], []
    metadata_only, text_changed, payload_diffs = [], [], []
    report = {}

    for name, u in sorted(new.items()):
        if ref is None:
            bad = forbidden(args.objdump, u['object'])
            report[name] = {'forbidden_new': bad}
            if bad:
                fails.append((name, 'forbidden mnemonics: ' + ','.join(bad)))
            continue

        ref_name = inv_role.get(name, name)
        if ref_name not in ref:
            fails.append((name, 'REF unit missing (new role?)'))
            continue
        h_new, h_ref = sha256_file(u['object']), sha256_file(ref[ref_name]['object'])
        ns, rs = sections(u['object']), sections(ref[ref_name]['object'])
        exec_changed = sorted(
            s for s in set(ns) | set(rs)
            if s.startswith('.text') and ns.get(s) != rs.get(s)
        )
        payload_changed = sorted(
            s for s in set(ns) | set(rs)
            if not s.startswith('.debug') and not s.startswith('.rela.debug')
            and ns.get(s) != rs.get(s)
        )
        text_equal = not exec_changed
        entry = {
            'reason': EXPECTED_DIFFERS.get(name, DECL_ONLY.get(name, 'UNEXPECTED')),
            'ref_unit': ref_name,
            'full_sha_equal': h_new == h_ref,
            'text_equal': text_equal,
            'exec_sections_changed': exec_changed,
            'payload_sections_changed': payload_changed,
        }
        if h_new == h_ref:
            same.append(name)
        else:
            differs.append(name)
            if text_equal:
                metadata_only.append(name)
                if payload_changed:
                    payload_diffs.append(name)

        if text_equal:
            if name in EXPECTED_DIFFERS:
                warnings.append((name, 'predicted code change did not happen'))
            entry['forbidden_new'] = []
            report[name] = entry
            continue

        text_changed.append(name)
        if name not in EXPECTED_DIFFERS:
            why = 'declaration-only consumer text changed' if name in DECL_ONLY else 'UNEXPECTED code change'
            fails.append((name, why))
        a = syms(args.nm, u['object'], False), syms(args.nm, u['object'], True)
        b = syms(args.nm, ref[ref_name]['object'], False), syms(args.nm, ref[ref_name]['object'], True)
        entry.update({
            'defined_added': sorted(a[0] - b[0]),
            'defined_removed': sorted(b[0] - a[0]),
            'undef_added': sorted(a[1] - b[1]),
            'undef_removed': sorted(b[1] - a[1]),
            'forbidden_new': forbidden(args.objdump, u['object']),
        })
        if entry['forbidden_new']:
            fails.append((name, 'forbidden mnemonics: ' + ','.join(entry['forbidden_new'])))
        report[name] = entry

    flag_fails, flag_summary = check_variant_flags(new, args.trace, args.early_flip)
    fails.extend(flag_fails)

    result = {
        'status': 'FAIL' if fails else 'PASS',
        'new_manifest': args.new_manifest,
        'ref_manifest': ref_path,
        'trace': args.trace,
        'units': len(new),
        'full_sha_identical': len(same),
        'full_sha_differs': sorted(differs),
        'metadata_only': sorted(metadata_only),
        'code_changed': sorted(text_changed),
        'expected_code_changed': sorted(EXPECTED_DIFFERS) if ref else [],
        'payload_only_diffs': sorted(payload_diffs),
        'flags': flag_summary,
        'warnings': warnings,
        'failures': fails,
        'report': report,
    }
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')

    if ref is not None:
        print('units=%d full_sha_identical=%d full_sha_differs=%d' % (len(new), len(same), len(differs)))
        print('code_changed :', ', '.join(sorted(text_changed)))
        print('metadata_only:', len(metadata_only), 'units (debug/build paths; code identical)')
        print('payload_only :', len(payload_diffs), 'units (rodata __FILE__ build paths; code identical)')
        print('skipped_code : %d units with executable sections identical to reference' % (len(new) - len(text_changed)))
    else:
        print('units=%d mode=standalone-isa-and-flags' % len(new))
    print('flags        : trace=%s early_flip=%s async=%s' % (
        len(flag_summary['present_trace']), len(flag_summary['early_flip']), len(flag_summary['async_present'])))
    for w in warnings:
        print('WARN', w[0], '-', w[1])
    for f in fails:
        print('FAIL', f[0], '-', f[1])
    if args.out:
        print('report  :', args.out)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
