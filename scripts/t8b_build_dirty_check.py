"""Build and verify epoch + XXH3 dirty-check on PC (-O2) and Switch 2 (-O2 -mno-outline-atomics).
Recompiles ONLY the 3 modified Switch 2 objects (backend.cpp, buffer_cache.cpp, texture_cache.cpp)
on top of the accepted -O2 archive 9bf40f05... (32039a12).
"""
from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys

project = Path(__file__).resolve().parents[1]
base = Path.home() / 'e3-t8-videocore-20261123'
up = Path.home() / 'e3-t5-f952-20261123/upstream'
t5_build = Path.home() / 'e3-t5-f952-20261123/build'
o2_base = Path.home() / 'e3-t8b-o2-v2-20261123'
nodrain_native = Path.home() / 'e3-t8b-nodrain-native-20261123'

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

def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(cmd, label, cwd=None, extra_env=None):
    cmd = [str(x) for x in cmd]
    e = dict(env)
    if extra_env:
        e.update(extra_env)
    p = subprocess.run(cmd, env=e, cwd=cwd, capture_output=True, text=True)
    (root / (label + '.log')).write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        sys.stderr.write(f'FAILED {label} rc={p.returncode}\n{(p.stdout + p.stderr)[-2000:]}\n')
        raise SystemExit(p.returncode)
    return p.stdout

# 1. Verify accepted -O2 base archive integrity.
src_archive = o2_base / 'libshadps4_videocore_sw2.a'
src_sha = sha256(src_archive)
assert src_sha == '9bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f', src_sha

# 2. Generate fresh Switch overlay in root.
run(['python3', project / 'scripts/t8_prepare_overlay.py'], 'overlay')

# 3. PC -O2 tests:
# 3a. dirty_check_o2 unit test (64 KiB direct write + GpuModified UAV coherence + epoch wrap).
run([
    'g++', '-std=gnu++23', '-O2', '-Wall', '-Wextra',
    '-I' + str(root / 'include'),
    '-I' + str(up / 'externals/xxhash'),
    project / 'renderer/switch_videocore/tests/dirty_check_o2.cpp',
    '-o', root / 'dirty_check_o2',
], 'pc-dirty-check-compile')
dirty_test_out = run([root / 'dirty_check_o2'], 'pc-dirty-check-run').strip()
print(dirty_test_out, flush=True)

# 3b. fetch_shader_relocated at -O2.
cfg = json.loads((base / 'toolchain-flags.json').read_text())
cc = cfg['cc']
base_flags = [
    ('-O2' if x == '-O0' else x).replace(str(base / 'include'), str(root / 'include'))
    for x in cfg['flags']
]
base_flags.insert(base_flags.index('-O2') + 1, '-mno-outline-atomics')
host_flags = [
    x for x in base_flags
    if not x.startswith(('-mcpu=', '-mtp=', '-fPIE', '-fmax-errors=', '-mno-outline-atomics'))
] + ['-D__SWITCH2__', '-include', str(root / 'include/t8_guest_memory.h')]
fetch_src = root / 'src/shader_recompiler/frontend/fetch_shader.cpp'
for name, src in [('fetch', fetch_src), ('decode', up / 'src/shader_recompiler/frontend/decode.cpp')]:
    run(['g++', *host_flags, '-c', src, '-o', root / f'{name}-host-o2.o'], f'{name}-host-o2')
tests_dir = project / 'renderer/switch_videocore/tests'
spd_srcs = [p for p in (up / 'externals/spdlog/src').rglob('*.cpp') if p.name not in ['os_windows.cpp', 'wincolor_sink.cpp']]
run([
    'g++', *host_flags, '-pthread',
    tests_dir / 'fetch_shader_relocated.cpp', tests_dir / 'fetch_shader_host_support.cpp',
    root / 'fetch-host-o2.o', root / 'decode-host-o2.o', up / 'src/shader_recompiler/frontend/format.cpp',
    *spd_srcs, '-Wl,--gc-sections', '-o', root / 'fetch-test-o2',
], 'fetch-host-o2-link')
fetch_test_out = run([root / 'fetch-test-o2'], 'fetch-host-o2-run').strip()
print('FETCH_HOST_O2_PASS:', fetch_test_out, flush=True)

# 3c. Native PC replay (-O2) on flip_2268 and flip_1686.
native = root / 'native'
native.mkdir()
shutil.copytree(nodrain_native / 'src', native / 'src')
shutil.copy2(project / 'renderer/switch_videocore/abi/backend.cpp', native / 'src/backend.cpp')
shutil.copy2(project / 'renderer/switch_videocore/include/t8_dirty_check.h', native / 'src/t8_dirty_check.h')
for obj_name in ['main.o', 'readback.o']:
    shutil.copy2(nodrain_native / obj_name, native / obj_name)

native_cmds = json.loads((nodrain_native / 'commands.json').read_text())
compile_backend = [
    ('-O2' if x in ('-O0', '-O1', '-O3') else x).replace(str(nodrain_native), str(native))
    for x in native_cmds[0]['command']
]
if '-O2' not in compile_backend:
    compile_backend.insert(1, '-O2')
compile_backend.insert(1, '-I' + str(up / 'externals/xxhash'))
link_native = [x.replace(str(nodrain_native), str(native)) for x in native_cmds[3]['command']]
run(compile_backend, 'native-compile-backend-o2', cwd=t5_build)
run(link_native, 'native-link', cwd=t5_build)

expected_frames = {
    '2268': {
        'manifest': Path.home() / 'e3-t5-f952-20261123/capture/manifest-ext4.json',
        'ref_rgba': nodrain_native / 'color-2268/present-1.rgba',
        'max_diff_pixels': 200,
        'max_channel_delta': 16,
        'inv_png': '99ee16370b136156215c24ac7182f4747f0ddb37d4224bceb6919476568f3d6e',
    },
    '1686': {
        'manifest': Path.home() / 'e3-t5-f952-20261123/generic-1686-v1/manifest.json',
        'ref_rgba': nodrain_native / 'color-1686/present-1.rgba',
        'max_diff_pixels': 40,
        'max_channel_delta': 1,
        'inv_png': '99ee16370b136156215c24ac7182f4747f0ddb37d4224bceb6919476568f3d6e',
    },
}
native_results = {}
for frame, spec in expected_frames.items():
    rdir = native / f'color-{frame}'
    rdir.mkdir()
    (rdir / 'user-data').mkdir()
    cmd = [
        'xvfb-run', '-a',
        '-e', str(rdir / 'xvfb.log'),
        '-s', '-screen 0 1280x720x24 -extension GLX',
        str(native / 'native-replay'),
        str(spec['manifest']),
        '0x56420000',
    ]
    out = run(
        cmd, f'native-run-{frame}', cwd=rdir,
        extra_env={
            'T8B_SUBMIT_PROBE': '0',
            'XDG_DATA_HOME': str(rdir / 'user-data'),
            'SDL_AUDIO_DRIVER': 'dummy',
            'SDL_VIDEODRIVER': 'x11',
            'LP_NUM_THREADS': '1',
        },
    )
    assert 'T8B_ERROR' not in out, out
    assert out.count('T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE') == 6
    assert (rdir / 'submit-0.rgba').read_bytes() == (rdir / 'present-1.rgba').read_bytes()
    assert (rdir / 'present-1.rgba').read_bytes() == (rdir / 'present-2.rgba').read_bytes()
    assert (rdir / 'present-3.rgba').read_bytes() == bytes([64, 64, 64, 255]) * (1920 * 1080)
    cur = (rdir / 'present-1.rgba').read_bytes()
    ref = spec['ref_rgba'].read_bytes()
    diff_pixels = 0
    max_delta = 0
    for i in range(0, len(cur), 4):
        d = max(abs(cur[i] - ref[i]), abs(cur[i + 1] - ref[i + 1]), abs(cur[i + 2] - ref[i + 2]))
        if d:
            diff_pixels += 1
            if d > max_delta:
                max_delta = d
    assert diff_pixels <= spec['max_diff_pixels'] and max_delta <= spec['max_channel_delta'], (frame, diff_pixels, max_delta)
    pngs = {name: sha256(rdir / name) for name in ['submit-0.png', 'present-1.png', 'present-2.png', 'present-3.png']}
    assert pngs['submit-0.png'] == pngs['present-1.png'] == pngs['present-2.png']
    assert pngs['present-3.png'] == spec['inv_png']
    native_results[frame] = dict(pngs=pngs, diff_rgb_pixels=diff_pixels, max_channel_delta=max_delta, gpu_drain_count=6, pass_all=True)

# 4. Recompile ONLY the 3 modified Switch 2 objects with -O2 -mno-outline-atomics -mtp=soft.
sw_flags = base_flags + ['-D__SWITCH2__', '-include', str(root / 'include/t8_guest_memory.h')]
abi_dir = root / 'abi'
abi_dir.mkdir()
for name in ['backend.cpp', 'lift_videocore_abi.h']:
    shutil.copy2(project / 'renderer/switch_videocore/abi' / name, abi_dir / name)
abi_flags = sw_flags + ['-I' + str(abi_dir)]

obj_backend = root / 'backend.cpp.o'
obj_bc = root / 'src__video_core__buffer_cache__buffer_cache.cpp.o'
obj_tc = root / 'src__video_core__texture_cache__texture_cache.cpp.o'

run([cc, *abi_flags, '-c', abi_dir / 'backend.cpp', '-o', obj_backend], 'sw-compile-backend')
run([cc, *sw_flags, '-c', root / 'src/video_core/buffer_cache/buffer_cache.cpp', '-o', obj_bc], 'sw-compile-buffer-cache')
run([cc, *sw_flags, '-c', root / 'src/video_core/texture_cache/texture_cache.cpp', '-o', obj_tc], 'sw-compile-texture-cache')

# 5. Repackage archive replacing ONLY those 3 members on top of 9bf40f05...
archive = root / 'libshadps4_videocore_sw2.a'
shutil.copy2(src_archive, archive)
prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
run([prefix + 'ar', 'rD', archive, obj_backend, obj_bc, obj_tc], 'archive-replace')
run([prefix + 'ranlib', '-D', archive], 'ranlib')

# 6. Whole-archive link bank check + nm -u empty + no unexpected __aarch64_* + 6 lift_vc_* + TLS audit.
elf = root / 'abi-link-bank.elf'
run([
    cc, '-specs=/opt/devkitpro/libounce/switch.specs',
    '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE',
    '-Wl,-Map,' + str(root / 'abi-link-bank.map'),
    '-o', elf, o2_base / 'link_bank.cpp.o',
    '-Wl,--whole-archive', archive, '-Wl,--no-whole-archive',
    '-L/opt/devkitpro/portlibs/switch2/lib', '-L/opt/devkitpro/libounce/lib',
    '-lkaihen', '-lvulkan', '-lnx', '-lm',
], 'whole-archive')
undef = run([prefix + 'nm', '-u', elf], 'bank-undefined').strip()
assert not undef, undef

member_undef = run([prefix + 'nm', '-g', '-u', '-P', archive], 'undefined-member-symbols')
outline_refs = sorted({
    line.split()[0] for line in member_undef.splitlines()
    if '__aarch64_' in line and '__aarch64_read_tp' not in line
})
assert not outline_refs, f'Unexpected outline-atomic refs: {outline_refs}'

defs = run([prefix + 'nm', '-g', '--defined-only', '-P', archive], 'defined-symbols').splitlines()
required = [
    'lift_vc_init',
    'lift_vc_register_buffers',
    'lift_vc_submit_gfx',
    'lift_vc_present',
    'lift_vc_invalidate_memory',
    'lift_vc_shutdown',
]
for sym in required:
    assert any(line.startswith(sym + ' T ') for line in defs), sym

run(['python3', project / 'scripts/t8b_audit_switch_tls.py', archive, root / 'tls-audit.json', '--require-clean'], 'tls-audit')
tls_audit = json.loads((root / 'tls-audit.json').read_text())
assert tls_audit['member_count'] == 185, tls_audit['member_count']

# 7. Export to worktree dist/ and verify SHA-256.
dist_dir = project / 'dist'
dist_dir.mkdir(exist_ok=True)
dist_archive = dist_dir / 'libshadps4_videocore_sw2.a'
shutil.copy2(archive, dist_archive)

ext4_bytes = archive.stat().st_size
ext4_sha = sha256(archive)
dist_bytes = dist_archive.stat().st_size
dist_sha = sha256(dist_archive)
assert ext4_bytes == dist_bytes and ext4_sha == dist_sha

summary = dict(
    base_archive_sha256=src_sha,
    archive_ext4=str(archive),
    archive_dist=str(dist_archive),
    bytes=dist_bytes,
    sha256=dist_sha,
    rebuilt_objects=[obj_backend.name, obj_bc.name, obj_tc.name],
    outline_atomic_refs=outline_refs,
    bank_undefined=[],
    required_symbols=required,
    dirty_check_o2=dirty_test_out,
    fetch_host_o2=fetch_test_out,
    native_pc=native_results,
    tls_audit=tls_audit,
)
(root / 'summary.json').write_text(json.dumps(summary, indent=2))
print('DIRTY_CHECK_READY', dist_bytes, dist_sha, flush=True)
print(json.dumps(dict(native_pc=native_results, tls_audit=tls_audit), indent=2), flush=True)
