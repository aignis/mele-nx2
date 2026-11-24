"""Build and validate persistent directory pipeline cache + VkPipelineCache (vkpc.bin)
on PC (-O2, 3-boot test + full parity) and Switch 2 (-O2 -mno-outline-atomics -mtp=soft).
Recompiles ONLY the 5 modified Switch 2 objects over accepted O2 archive 9bf40f05...
"""
from pathlib import Path
import hashlib, json, os, re, shutil, subprocess, sys

project = Path(__file__).resolve().parents[1]
drain_script = project.parent/'wt-e3-t8b-drain-completion/scripts/t8_drain_overlay.py'
drain_library = Path.home()/'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a'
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
    T8_DRAIN_OVERLAY_INPUT=str(drain_script),
    T8_DRAIN_LIBRARY=str(drain_library),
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
    p = subprocess.run(cmd, env=e, cwd=cwd, capture_output=True, text=True, timeout=120 if label.startswith(('pc-cache-boot','native-run')) else 900)
    (root / (label + '.log')).write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        sys.stderr.write(f'FAILED {label} rc={p.returncode}\n{(p.stdout + p.stderr)[-2500:]}\n')
        raise SystemExit(p.returncode)
    return p.stdout + p.stderr

def compare_rgba(cur_path: Path, ref_path: Path):
    cur = cur_path.read_bytes()
    ref = ref_path.read_bytes()
    assert len(cur) == len(ref)
    diff_pixels = 0
    max_delta = 0
    for i in range(0, len(cur), 4):
        d = max(abs(cur[i] - ref[i]), abs(cur[i + 1] - ref[i + 1]), abs(cur[i + 2] - ref[i + 2]))
        if d:
            diff_pixels += 1
            if d > max_delta:
                max_delta = d
    return diff_pixels, max_delta

# 1. Verify accepted O2 base archive integrity.
src_archive = drain_library
src_sha = sha256(src_archive)
assert not (project/'renderer/switch_videocore/include/t8_dirty_check.h').exists()
assert src_sha == '6f46e5fddfe79931ada4d74a9c0e0caa755b2da96753918dbea2d155b87c1ada', src_sha

# 2. Generate Switch/PC-cache overlay in root.
run(['python3', project / 'scripts/t8_prepare_overlay.py'], 'overlay')

# Host fetch/parser test; no dirty-check code or inputs.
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

run(['g++', '-std=c++23', '-O2', '-I'+str(root/'include'), '-I'+str(up/'externals/xxhash'), project/'renderer/switch_videocore/tests/cache_io_negative.cpp', '-o', root/'cache-negative'], 'negative-compile')
run([root/'cache-negative', root/'negative-fixtures'], 'cache-negative')

# 4. Build native PC replay (-O2) WITH our patched cache_storage, vk_pipeline_cache, vk_pipeline_serialization, backend.cpp!
native = root / 'native'
native.mkdir()
shutil.copytree(nodrain_native / 'src', native / 'src')
shutil.copy2(project / 'renderer/switch_videocore/abi/backend.cpp', native / 'src/backend.cpp')

for obj_name in ['main.o', 'readback.o']:
    shutil.copy2(nodrain_native / obj_name, native / obj_name)

native_cmds = json.loads((nodrain_native / 'commands.json').read_text())
# Extract clang++ flags from backend compile command, add -O2, -DME1_PC_PIPELINE_CACHE_OVERLAY, and overlay include/
pc_base_cmd = [
    ('-O2' if x in ('-O0', '-O1', '-O3') else x).replace(str(nodrain_native), str(native))
    for x in native_cmds[0]['command'][:-4]
]
if '-O2' not in pc_base_cmd:
    pc_base_cmd.insert(1, '-O2')
# Put overlay include FIRST so vk_pipeline_cache.h and common/serdes.h override upstream!
pc_base_cmd.insert(1, '-I' + str(root / 'include'))
pc_base_cmd.insert(1, '-DME1_PC_PIPELINE_CACHE_OVERLAY')
pc_base_cmd.insert(1, '-DT8_CACHE_HORIZON_TEST')
pc_base_cmd.insert(1, '-I' + str(up / 'externals/xxhash'))

# Also need only the 2 PC-compatible headers in a clean pc_inc dir (NOT Switch-only emulator_settings.h/memory.h!)
pc_inc = root / 'pc_inc'
for rel_h in ['common/serdes.h', 'video_core/renderer_vulkan/vk_pipeline_cache.h', 't8_cache_io.h', 't8_cache_identity.h', 'video_core/cache_storage.h', 'video_core/amdgpu/liverpool.h']:
    dst_h = pc_inc / rel_h
    dst_h.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / 'include' / rel_h, dst_h)
pc_base_cmd = [x.replace(str(root / 'include'), str(pc_inc)) for x in pc_base_cmd]

run([*pc_base_cmd, '-c', native / 'src/backend.cpp', '-o', native / 'backend.o'], 'pc-compile-backend')
run([*pc_base_cmd, '-c', root / 'src/video_core/cache_storage.cpp', '-o', native / 'cache_storage.o'], 'pc-compile-cache-storage')
run([*pc_base_cmd, '-c', root / 'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp', '-o', native / 'vk_pipeline_cache.o'], 'pc-compile-vkpc')
run([*pc_base_cmd, '-c', root / 'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp', '-o', native / 'vk_pipeline_serialization.o'], 'pc-compile-vkser')
run([*pc_base_cmd, '-c', root/'src/video_core/amdgpu/liverpool.cpp', '-o', native/'liverpool.o'], 'pc-compile-drain')
run([*pc_base_cmd, '-c', up/'src/video_core/buffer_cache/buffer_cache.cpp', '-o', native/'buffer_cache.o'], 'pc-compile-drain-buffer')
run([*pc_base_cmd, '-c', up/'src/core/libraries/videoout/driver.cpp', '-o', native/'videoout.o'], 'pc-compile-drain-videoout')

# Replace the 3 CMakeFiles objects in the link command with our freshly compiled PC overlay objects!
replacements = {
    'CMakeFiles/shadps4.dir/src/video_core/amdgpu/liverpool.cpp.o':str(native/'liverpool.o'),
    'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/buffer_cache.cpp.o':str(native/'buffer_cache.o'),
    'CMakeFiles/shadps4.dir/src/core/libraries/videoout/driver.cpp.o':str(native/'videoout.o'),
    'CMakeFiles/shadps4.dir/src/video_core/cache_storage.cpp.o': str(native / 'cache_storage.o'),
    'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp.o': str(native / 'vk_pipeline_cache.o'),
    'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp.o': str(native / 'vk_pipeline_serialization.o'),
}
link_native = []
replaced = set()
for tok in native_cmds[3]['command']:
    tok2 = tok.replace(str(nodrain_native), str(native))
    matched = False
    for k, v in replacements.items():
        if tok2.endswith(k):
            link_native.append(v)
            replaced.add(k)
            matched = True
            break
    if not matched:
        link_native.append(tok2)
assert len(replaced) == 6, f'Expected 6 replaced objects, got {replaced}'
run(link_native, 'pc-link-native', cwd=t5_build)

# 5. PC 3-boot persistent pipeline cache validation on flip_1686 in a clean ME1_T8_CACHE_DIR!
cache_dir = root / 'pc-cache-dir'
cache_dir.mkdir()
manifest_1686 = Path.home() / 'e3-t5-f952-20261123/generic-1686-v1/manifest.json'
ref_1686_rgba = nodrain_native / 'color-1686/present-1.rgba'
boot_results = {}

selected_dir = None
profile_quarantines = {}
for boot_idx in range(1, 11):
    if boot_idx in [5, 7]:
        old_dir=selected_dir
        old_profile=old_dir/"profile.bin"
        old_profile.rename(old_dir/"profile.bin.preserved")
        if boot_idx == 7:
            old_profile.write_bytes(b"BAD")
        profile_quarantines[boot_idx]=dict(path=str(old_dir),hashes={str(f.relative_to(old_dir)):sha256(f) for f in old_dir.iterdir() if f.is_file()})
    if boot_idx == 4:
        for cache_file in cache_dir.rglob("*"):
            if cache_file.is_file():
                blob=bytearray(cache_file.read_bytes())
                if len(blob)>=80:
                    blob[0]=ord("0") if blob[0]!=ord("0") else ord("1")
                    cache_file.write_bytes(blob)
    if boot_idx == 3:
        # Corrupt vkpc.bin and truncate one .key file to verify resilience (no ASSERT, no crash).
        vkpc_file = selected_dir / 'vkpc.bin'
        vkpc_file.write_bytes(b'CORRUPT_VKPC_HEADER_0123456789ABCDEF')
        key_files = sorted(selected_dir.glob('*.key'))
        assert key_files, 'No .key files generated by boot 1'
        key_files[0].write_bytes(b'\x01\x00\x00')  # truncated to 3 bytes
    rdir = native / f'cache-boot-{boot_idx}'
    rdir.mkdir()
    (rdir / 'user-data').mkdir()
    out = run(
        [
            'xvfb-run', '-a', '-e', str(rdir / 'xvfb.log'),
            '-s', '-screen 0 1280x720x24 -extension GLX',
            str(native / 'native-replay'), str(manifest_1686), '0x56420000',
        ],
        f'pc-cache-boot-{boot_idx}',
        cwd=rdir,
        extra_env={
            'T8B_SUBMIT_PROBE': '0',
            'XDG_DATA_HOME': str(rdir / 'user-data'),
            'ME1_T8_CACHE_DIR': str(cache_dir),
            'T8_TEST_HORIZON_RENAME': '1',
            'T8_TEST_PROFILE_VARIANT': '1' if boot_idx in [9,10] else '0',
            'SDL_AUDIO_DRIVER': 'dummy',
            'SDL_VIDEODRIVER': 'x11',
            'LP_NUM_THREADS': '1',
        },
    )
    assert 'T8B_ERROR' not in out, out
    match=re.search(r'T8_CACHE_DIR (.+)',out)
    assert match, 'Missing selected cache generation'
    previous_dir=selected_dir
    selected_dir=Path(match.group(1).strip())
    if boot_idx in [2, 6, 8, 10]: assert 'T8_TEST_RENAME_EEXIST' in out, ('no simulated Horizon replacement', boot_idx)
    assert (rdir/'submit-0.rgba').read_bytes()==(rdir/'present-1.rgba').read_bytes()==(rdir/'present-2.rgba').read_bytes(), ('within-run parity',boot_idx)
    dp, md = compare_rgba(rdir / 'present-1.rgba', ref_1686_rgba)
    assert dp <= 40 and md <= 1, (boot_idx, dp, md)
    vkpc_file = selected_dir / 'vkpc.bin'
    assert vkpc_file.exists() and vkpc_file.stat().st_size >= 32, f'Boot {boot_idx}: missing/small vkpc.bin'
    serial_dir = selected_dir
    keys = list(serial_dir.glob('*.key'))
    spvs = list(serial_dir.glob('*.spv'))
    tmps = list(serial_dir.glob('*.tmp')) + list(cache_dir.glob('*.tmp'))
    assert not tmps, f'Leftover .tmp files after boot {boot_idx}: {tmps}'
    preloaded_m = re.search(r'Preloaded (\d+) pipelines', out)
    preloaded = int(preloaded_m.group(1)) if preloaded_m else 0
    loaded_vkpc = 'Loaded VkPipelineCache blob' in out
    if boot_idx == 1:
        assert len(keys) > 0 and len(spvs) > 0, (len(keys), len(spvs))
    elif boot_idx == 2:
        assert preloaded > 0, f'Boot 2 did not preload pipelines! log snippet:\n{out[-1000:]}'
        assert loaded_vkpc, 'Boot 2 did not load vkpc.bin!'
    elif boot_idx == 3:
        assert 'Ignoring cache identity/size/read: vkpc.bin' in out
        assert 'Rejected cache identity/size/read:' in out
    elif boot_idx in [4,5,7,9]:
        assert preloaded == 0 and not loaded_vkpc
        assert selected_dir != previous_dir
    elif boot_idx in [6,8,10]:
        assert preloaded == 45 and loaded_vkpc
        assert selected_dir == previous_dir
    for evidence in profile_quarantines.values():
        old=Path(evidence['path'])
        assert all(sha256(old/name)==h for name,h in evidence['hashes'].items()), 'Quarantined files changed'
    boot_results[f'boot_{boot_idx}'] = dict(
        keys=len(keys), spvs=len(spvs), vkpc_bytes=vkpc_file.stat().st_size,
        preloaded=preloaded, loaded_vkpc=loaded_vkpc, diff_rgb_pixels=dp, max_channel_delta=md,
    )
    print(f'PC_CACHE_BOOT_{boot_idx}_PASS:', boot_results[f'boot_{boot_idx}'], flush=True)

# 6. Full PC parity on flip_2268 + flip_1686 (without ME1_T8_CACHE_DIR, clean poison/invalidation check).
expected_frames = {
    '2268': {
        'manifest': Path.home() / 'e3-t5-f952-20261123/capture/manifest-ext4.json',
        'ref_rgba': nodrain_native / 'color-2268/present-1.rgba',
        'max_diff_pixels': 200,
        'max_channel_delta': 16,
        'inv_png': '99ee16370b136156215c24ac7182f4747f0ddb37d4224bceb6919476568f3d6e',
    },
    '1686': {
        'manifest': manifest_1686,
        'ref_rgba': ref_1686_rgba,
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
    out = run(
        [
            'xvfb-run', '-a', '-e', str(rdir / 'xvfb.log'),
            '-s', '-screen 0 1280x720x24 -extension GLX',
            str(native / 'native-replay'), str(spec['manifest']), '0x56420000',
        ],
        f'native-run-{frame}',
        cwd=rdir,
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
    dp, md = compare_rgba(rdir / 'present-1.rgba', spec['ref_rgba'])
    assert dp <= spec['max_diff_pixels'] and md <= spec['max_channel_delta'], (frame, dp, md)
    pngs = {name: sha256(rdir / name) for name in ['submit-0.png', 'present-1.png', 'present-2.png', 'present-3.png']}
    assert pngs['submit-0.png'] == pngs['present-1.png'] == pngs['present-2.png']
    assert pngs['present-3.png'] == spec['inv_png']
    native_results[frame] = dict(pngs=pngs, diff_rgb_pixels=dp, max_channel_delta=md, gpu_drain_count=6, pass_all=True)

# 7. Recompile ONLY the 5 modified Switch 2 objects at -O2 -mno-outline-atomics -mtp=soft.
sw_flags = base_flags + ['-D__SWITCH2__', '-include', str(root / 'include/t8_guest_memory.h')]
abi_dir = root / 'abi'
abi_dir.mkdir()
for name in ['backend.cpp', 'lift_videocore_abi.h']:
    shutil.copy2(project / 'renderer/switch_videocore/abi' / name, abi_dir / name)
abi_flags = sw_flags + ['-I' + str(abi_dir)]

obj_backend = root / 'backend.cpp.o'
obj_platform = root / 'platform.o'
obj_cs = root / 'src__video_core__cache_storage.cpp.o'
obj_vkpc = root / 'src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o'
obj_vkser = root / 'src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o'

run([cc, *abi_flags, '-c', abi_dir / 'backend.cpp', '-o', obj_backend], 'sw-compile-backend')
run([cc, *sw_flags, '-c', project / 'renderer/switch_videocore/platform.cpp', '-o', obj_platform], 'sw-compile-platform')
run([cc, *sw_flags, '-c', root / 'src/video_core/cache_storage.cpp', '-o', obj_cs], 'sw-compile-cache-storage')
run([cc, *sw_flags, '-c', root / 'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp', '-o', obj_vkpc], 'sw-compile-vkpc')
run([cc, *sw_flags, '-c', root / 'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp', '-o', obj_vkser], 'sw-compile-vkser')

# 8. Repackage exactly five cache-only objects over accepted 32039a12 O2.
archive = root / 'libshadps4_videocore_sw2.a'
shutil.copy2(src_archive, archive)
prefix = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
run([prefix + 'ar', 'rD', archive, obj_backend, obj_platform, obj_cs, obj_vkpc, obj_vkser], 'archive-replace')
run([prefix + 'ranlib', '-D', archive], 'ranlib')

# 9. Whole-archive link bank check + nm -u empty + 0 unexpected __aarch64_* + 6 lift_vc_* + TLS audit.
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

# 10. Export to worktree dist/ and verify SHA-256.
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
    drain_commit='6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89',
    drain_overlay_sha256=sha256(drain_script),
    archive_ext4=str(archive),
    archive_dist=str(dist_archive),
    bytes=dist_bytes,
    sha256=dist_sha,
    rebuilt_objects=[obj_backend.name, obj_platform.name, obj_cs.name, obj_vkpc.name, obj_vkser.name],
    outline_atomic_refs=outline_refs,
    bank_undefined=[],
    required_symbols=required,
    fetch_host_o2=fetch_test_out,
    pc_3boot_cache=boot_results,
    profile_quarantines=profile_quarantines,
    native_pc=native_results,
    tls_audit=tls_audit,
)
(root / 'summary.json').write_text(json.dumps(summary, indent=2))
run(['python3', project / 'scripts/t8b_verify_cache_provenance.py', root], 'provenance')
print('PIPELINE_CACHE_READY', dist_bytes, dist_sha, flush=True)
print(json.dumps(dict(pc_3boot_cache=boot_results, native_pc=native_results, tls_audit=tls_audit), indent=2), flush=True)

run(['python3', project / 'scripts/t8b_verify_cache_hardening.py', root], 'hardening-negatives')
