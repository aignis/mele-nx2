#!/usr/bin/env python3
"""Unified NRO gate: check_nro + PC QEMU/hosrun boot + tools/audit_isa.py."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MARKERS = [
    'HOS_AFFINITY',
    'application budget 0x140000000',
    'LIFT_NATIVE_POLICY',
    'LIFT_VC_WINDOW',
    'T8_BRIDGE',
    'T3059',
    'sceKernelIsNeoMode=false; PS4 capture mode',
    'LIFT_ABORT',
    'svcExitProcess',
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def infer_task(nro_path):
    for part in [nro_path.name] + list(reversed(nro_path.parts)):
        m = re.search(r'(t\d+)', part, re.IGNORECASE)
        if m:
            return m.group(1).lower()
    return 'gate'


def resolve_out(out_arg, nro_path):
    if out_arg:
        p = Path(out_arg).resolve()
        if p.suffix == '.json':
            return p, p.parent
        return p / 'gate.json', p
    task = infer_task(nro_path)
    out_dir = (Path.cwd() / 'out' / task).resolve()
    return out_dir / 'gate.json', out_dir


def resolve_existing(explicit, candidates):
    if explicit:
        return Path(explicit).resolve()
    for c in candidates:
        if c.exists():
            return c.resolve()
    return candidates[0].resolve()


def run_check_nro(tools_dir, repo_root, nro, out_dir):
    script = resolve_existing(None, [
        repo_root / 'scripts/check_nro.py',
        Path.cwd() / 'scripts/check_nro.py',
        tools_dir.parent / 'scripts/check_nro.py',
    ])
    cn = subprocess.run([sys.executable, str(script), str(nro)], capture_output=True, text=True)
    log_path = out_dir / 'check_nro.log'
    log_path.write_text(cn.stdout + cn.stderr, encoding='utf-8')
    passed = (cn.returncode == 0 and 'FAIL' not in cn.stdout)
    return passed, {
        'status': 'PASS' if passed else 'FAIL',
        'rc': cn.returncode,
        'log': str(log_path),
    }


def run_pc_gate(args, repo_root, nro, out_dir):
    loader = resolve_existing(args.hosrun, [
        Path.cwd() / 'out/t2130-qemu/loader/src/hosrun',
        repo_root / 'out/t2130-qemu/loader/src/hosrun',
    ])
    lib_dir = resolve_existing(args.lib_dir, [
        Path.cwd() / 'out/t3482',
        repo_root / 'out/t3482',
    ])
    guest = Path(args.guest_image).resolve()
    sd = Path(args.sdmc_dir).resolve() / nro.stem
    if sd.exists():
        shutil.rmtree(sd)
    (sd / 'switch').mkdir(parents=True)
    shutil.copy2(nro, sd / 'switch' / nro.name)
    (sd / 'me1').mkdir()
    try:
        os.link(guest, sd / 'me1/guest_image.bin')
    except OSError:
        shutil.copy2(guest, sd / 'me1/guest_image.bin')

    cmd = [
        'timeout', '--signal=TERM', '--kill-after=5s', f'{args.timeout}s',
        '/usr/bin/qemu-aarch64-static', '-L', '/usr/aarch64-linux-gnu',
        '-E', 'HOS_CPU_CORES=6',
        '-E', f'LD_LIBRARY_PATH={lib_dir}',
        '-E', 'HOS_LOG_LEVEL=info',
        '-E', f'HOS_ARGV=sdmc:/switch/{nro.name}',
        '-E', 'HOS_BANK_MEMORY_SIZE=0x140000000',
        str(loader), '--sdmc', str(sd), str(nro),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=args.timeout + 30)
    log_path = out_dir / 'pc-gate.log'
    text = r.stdout + r.stderr
    log_path.write_text(text, encoding='utf-8')

    runs_dir = out_dir / 'runs'
    run_dirs = []
    base = sd / 'me1/runs'
    if base.is_dir():
        for fatal in base.rglob('t8-fatal.log'):
            run_dir = fatal.parent
            dest = runs_dir / run_dir.relative_to(sd)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(run_dir, dest, dirs_exist_ok=True)
            run_dirs.append(dest)

    fatal_text = ''
    for d in run_dirs:
        f = d / 't8-fatal.log'
        if f.is_file():
            fatal_text += f.read_text(errors='replace')

    fatal_line = next(
        (ln.strip() for ln in fatal_text.splitlines() if 'phase=vk_instance' in ln),
        next((ln.strip() for ln in fatal_text.splitlines() if 'schema=1' in ln), ''),
    )
    markers = {m: (m in text or m in fatal_text) for m in MARKERS}
    vk = 'phase=vk_instance' in fatal_text
    passed = (r.returncode == 0 and vk and all(markers.values()))
    return passed, {
        'status': 'PASS' if passed else 'FAIL',
        'rc': r.returncode,
        'vk_instance_phase': vk,
        'markers_passed': sum(1 for v in markers.values() if v),
        'markers_total': len(markers),
        'markers': markers,
        't8_fatal_first_failure': fatal_line,
        'log': str(log_path),
        'run_dirs': [str(d) for d in run_dirs],
    }


def run_audit_isa(tools_dir, args, nro, out_dir):
    manifest = Path(args.manifest).resolve() if args.manifest else (nro.parent / 'configured-inputs.json')
    isa_json = out_dir / 'isa.json'
    if not manifest.is_file():
        return False, {
            'status': 'FAIL',
            'error': f'missing manifest: {manifest}',
            'json': str(isa_json),
        }
    cmd = [
        sys.executable, str(tools_dir / 'audit_isa.py'),
        str(manifest), '--trace', args.trace, '--out', str(isa_json),
    ]
    if args.ref:
        cmd.extend(['--ref', str(Path(args.ref).resolve())])
    p = subprocess.run(cmd, capture_output=True, text=True)
    log_path = out_dir / 'audit_isa.log'
    log_path.write_text(p.stdout + p.stderr, encoding='utf-8')
    passed = (p.returncode == 0)
    detail = {
        'status': 'PASS' if passed else 'FAIL',
        'rc': p.returncode,
        'manifest': str(manifest),
        'ref': str(Path(args.ref).resolve()) if args.ref else None,
        'trace': args.trace,
        'json': str(isa_json),
        'log': str(log_path),
    }
    if isa_json.is_file():
        try:
            doc = json.loads(isa_json.read_text(encoding='utf-8'))
            detail['failures'] = doc.get('failures', [])
            detail['warnings'] = doc.get('warnings', [])
            detail['flags'] = doc.get('flags', {})
        except ValueError:
            pass
    return passed, detail


def main():
    ap = argparse.ArgumentParser(description='Unified NRO gate (check_nro, PC QEMU/hosrun, audit_isa)')
    ap.add_argument('nro', help='Path to .nro file')
    ap.add_argument('--trace', choices=('on', 'off'), required=True, help='Expected PRESENT_TRACE state')
    ap.add_argument('--out', default=None, help='Output gate.json path or directory (default: out/<task>/gate.json)')
    ap.add_argument('--ref', default=None, help='Optional reference configured-inputs.json for audit_isa.py')
    ap.add_argument('--manifest', default=None, help='Optional configured-inputs.json path (default: <nro_dir>/configured-inputs.json)')
    ap.add_argument('--hosrun', default=None, help='Path to hosrun loader')
    ap.add_argument('--lib-dir', default=None, help='Directory containing libhos_cpu.so')
    ap.add_argument('--guest-image', default='/home/icasula/me1-build/t4001-pc-sdmc/T3998-CP-FAST2-ME1/me1/guest_image.bin', help='Path to guest_image.bin')
    ap.add_argument('--sdmc-dir', default='/home/icasula/me1-build/gate-sdmc', help='Base directory for temporary sdmc')
    ap.add_argument('--timeout', type=int, default=60, help='QEMU/hosrun timeout in seconds')
    args = ap.parse_args()

    nro = Path(args.nro).resolve()
    if not nro.is_file():
        sys.exit(f'FAIL: NRO not found: {nro}')

    tools_dir = Path(__file__).resolve().parent
    repo_root = tools_dir.parent
    gate_json, out_dir = resolve_out(args.out, nro)
    out_dir.mkdir(parents=True, exist_ok=True)

    build_id = nro.read_bytes()[:0x50][0x40:0x50].hex()
    nro_sha = sha256_file(nro)

    check_ok, check_detail = run_check_nro(tools_dir, repo_root, nro, out_dir)
    pc_ok, pc_detail = run_pc_gate(args, repo_root, nro, out_dir)
    isa_ok, isa_detail = run_audit_isa(tools_dir, args, nro, out_dir)

    overall = check_ok and pc_ok and isa_ok
    gate_doc = {
        'status': 'PASS' if overall else 'FAIL',
        'nro': str(nro),
        'build_id': build_id,
        'sha256': nro_sha,
        'bytes': nro.stat().st_size,
        'trace': args.trace,
        'check_nro': check_detail,
        'pc_gate': pc_detail,
        'audit_isa': isa_detail,
    }
    gate_json.write_text(json.dumps(gate_doc, indent=2) + '\n', encoding='utf-8')

    print(f"GATE {gate_doc['status']} {nro.name} trace={args.trace}")
    print(f"build_id={build_id} sha256={nro_sha}")
    print(f"check_nro: {check_detail['status']}")
    print(f"pc_gate: {pc_detail['status']} rc={pc_detail['rc']} vk_instance={pc_detail['vk_instance_phase']} markers={pc_detail['markers_passed']}/{pc_detail['markers_total']}")
    print(f"audit_isa: {isa_detail['status']} trace={args.trace}")
    print(f"json: {gate_json}")
    return 0 if overall else 1


if __name__ == '__main__':
    sys.exit(main())
