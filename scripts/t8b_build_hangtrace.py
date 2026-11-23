"""Rebuild only backend.cpp, tile_manager.cpp and liverpool.cpp with stage tracing
and repackage libshadps4_videocore_sw2.a from the accepted 1fa45bbe fetchfix archive.
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

project = Path(__file__).resolve().parents[1]
base = Path.home() / 'e3-t8-videocore-20261123'
accepted_tls = Path.home() / 'e3-t8b-tlsfix-library-20261123'
accepted_fetch = Path.home() / 'e3-t8b-fetchfix-20261123'
root = Path(sys.argv[1]).resolve()
assert not root.exists(), f'Choose a new ext4 output directory: {root}'
assert str(root).startswith(str(Path.home()) + '/'), root
root.mkdir(parents=True)

env = dict(
    os.environ,
    T8_OVERLAY_ROOT=str(root),
    TMPDIR=str(root),
    DEVKITPRO='/opt/devkitpro',
    DEVKITA64='/opt/devkitpro/devkitA64',
)
commands = []

def run(cmd, label):
    cmd = [str(x) for x in cmd]
    commands.append(cmd)
    (root / 'commands.json').write_text(json.dumps(commands, indent=2))
    p = subprocess.run(cmd, env=env, capture_output=True, text=True)
    (root / (label + '.log')).write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        sys.stderr.write(f'FAILED {label} rc={p.returncode}\n{p.stdout}{p.stderr}\n')
        raise SystemExit(p.returncode)
    return p.stdout

# 1. Verify accepted fetchfix archive integrity before copying.
src_archive = accepted_fetch / 'libshadps4_videocore_sw2.a'
src_sha = hashlib.sha256(src_archive.read_bytes()).hexdigest()
assert src_sha == '2fffd9c90acca126f84068441c1a5b605c3f186a3560c277ec75dae95a51e52a', src_sha

# 2. Generate Switch overlay in new ext4 directory.
run(['python3', project / 'scripts/t8_prepare_overlay.py'], 'overlay')

# 3. Compile ONLY the 3 modified translation units.
c = json.loads((base / 'toolchain-flags.json').read_text())
cc = c['cc']
flags = [x.replace(str(base / 'include'), str(root / 'include')) for x in c['flags']]
flags += ['-D__SWITCH2__', '-include', str(root / 'include/t8_guest_memory.h')]

abi_dir = root / 'abi'
abi_dir.mkdir(exist_ok=True)
for name in ['backend.cpp', 'lift_videocore_abi.h']:
    shutil.copy2(project / 'renderer/switch_videocore/abi' / name, abi_dir / name)

abi_flags = flags + ['-I' + str(abi_dir)]

obj_backend = root / 'backend.cpp.o'
obj_tile = root / 'src__video_core__texture_cache__tile_manager.cpp.o'
obj_liverpool = root / 'src__video_core__amdgpu__liverpool.cpp.o'

run([cc, *abi_flags, '-c', abi_dir / 'backend.cpp', '-o', obj_backend], 'compile-backend')
run([cc, *flags, '-c', root / 'src/video_core/texture_cache/tile_manager.cpp', '-o', obj_tile], 'compile-tile-manager')
run([cc, *flags, '-c', root / 'src/video_core/amdgpu/liverpool.cpp', '-o', obj_liverpool], 'compile-liverpool')

# 4. Repackage archive replacing only the 3 objects.
archive = root / 'libshadps4_videocore_sw2.a'
shutil.copy2(src_archive, archive)
prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
run([prefix + 'ar', 'rD', archive, obj_backend, obj_tile, obj_liverpool], 'archive-replace')
run([prefix + 'ranlib', '-D', archive], 'ranlib')

# 5. Whole-archive link bank check + nm -u empty + 6 ABI symbols + t8b_stage_trace.
prior = json.loads((accepted_tls / 'commands.json').read_text())
cmd = next(x['command'] for x in prior if '-Wl,--whole-archive' in x['command'])
cmd = [
    x.replace(str(accepted_tls / 'abi-link-bank'), str(root / 'abi-link-bank'))
     .replace(str(accepted_tls / archive.name), str(archive))
    for x in cmd
]
run(cmd, 'whole-archive')
undef = run([prefix + 'nm', '-u', root / 'abi-link-bank.elf'], 'bank-undefined').strip()
assert not undef, undef

defs = run([prefix + 'nm', '-g', '--defined-only', '-P', archive], 'defined-symbols').splitlines()
required = [
    'lift_vc_init',
    'lift_vc_register_buffers',
    'lift_vc_submit_gfx',
    'lift_vc_present',
    'lift_vc_invalidate_memory',
    'lift_vc_shutdown',
    't8b_stage_trace',
]
for sym in required:
    assert any(line.startswith(sym + ' T ') for line in defs), sym

# 6. Full archive TLS + forbidden-instruction audit.
run(['python3', project / 'scripts/t8b_audit_switch_tls.py', archive, root / 'tls-audit.json', '--require-clean'], 'tls-audit')

# 7. Export to worktree dist/ and verify SHA-256.
dist_dir = project / 'dist'
dist_dir.mkdir(exist_ok=True)
dist_archive = dist_dir / 'libshadps4_videocore_sw2.a'
shutil.copy2(archive, dist_archive)

ext4_bytes = archive.stat().st_size
ext4_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
dist_bytes = dist_archive.stat().st_size
dist_sha = hashlib.sha256(dist_archive.read_bytes()).hexdigest()
assert ext4_bytes == dist_bytes and ext4_sha == dist_sha

summary = dict(
    base_archive_sha256=src_sha,
    archive_ext4=str(archive),
    archive_dist=str(dist_archive),
    bytes=dist_bytes,
    sha256=dist_sha,
    rebuilt_objects=[obj_backend.name, obj_tile.name, obj_liverpool.name],
    bank_undefined=[],
    required_symbols=required,
    tls_audit=json.loads((root / 'tls-audit.json').read_text()),
)
(root / 'summary.json').write_text(json.dumps(summary, indent=2))
print('HANGTRACE_READY', dist_bytes, dist_sha, flush=True)
print(json.dumps(summary['tls_audit'], indent=2), flush=True)
