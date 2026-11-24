#!/usr/bin/env python3
"""QEMU contract of the generated production boundary, with a Vulkan-free seam."""
import argparse, hashlib, json, os, resource, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
r = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--output', type=Path, required=True)
p.add_argument('--switch-results', type=Path, help='Exact NRO10 library results.json; also compile the full Switch TU')
a = p.parse_args(); out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
commands = []
def run(cmd, **kw):
    commands.append(cmd)
    return subprocess.run(cmd, check=True, **kw)
overlay = out/'overlay'
with (out/'overlay.log').open('w') as log:
    run([sys.executable, '-B', str(r/'scripts/t8_prepare_overlay.py')],
        env={**os.environ, 'T8_OVERLAY_ROOT': str(overlay), 'PYTHONDONTWRITEBYTECODE': '1', 'T8_DRAIN_OVERLAY_INPUT': str(r/'scripts/t8_drain_overlay.py'), 'T8_DRAIN_LIBRARY': str(Path.home()/'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a')}, stdout=log, stderr=subprocess.STDOUT)
cache_identity = (overlay/'cache-identity.json').read_bytes()
base_source = (overlay/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text()
run([sys.executable, '-B', str(r/'scripts/t8_compute_checkpoint_overlay.py'), '--root', str(overlay)])
assert (overlay/'cache-identity.json').read_bytes() == cache_identity
sys.path.insert(0, str(r/'scripts'))
from t8_gc_g4_overlay import _unwrap
from t8_compute_checkpoint_overlay import instrument
path = overlay/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp'
pre, cond, branch, original = _unwrap(path.read_text())
upstream = Path.home()/'e3-t5-f952-20261123/upstream'
assert original.strip() == (upstream/'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp').read_text().strip()
# Undo just this change: production body must match exactly, including ordering.
base = branch.replace('#ifdef __SWITCH__\n#include "t8_compute_checkpoint.h"\n#endif\n', '', 1)
base = base.replace('\n#ifdef __SWITCH__\n    bool t8_compute_trace = false;\n#endif', '', 1)
base = base.replace('\n#ifdef __SWITCH__\n        t8_compute_trace = t8_compute_checkpoint_begin(pipeline_hash);\n#endif', '', 1)
base = base.replace('#ifdef __SWITCH__\n    if (t8_compute_trace) t8_compute_checkpoint("get_return", it->second.get() != nullptr);\n#endif\n    return it->second.get();', '    return it->second.get();', 1)
assert instrument(base) == branch
assert _unwrap(base_source)[2] == base
assert _unwrap(base_source)[3] == original
# Reapplication must fail before touching generated files.
try:
    instrument(branch)
except RuntimeError as error:
    assert 'already installed' in str(error)
else:
    raise AssertionError('duplicate instrumentation accepted')
start = branch.index('const ComputePipeline* PipelineCache::GetComputePipeline() {')
end = branch.index('\nbool PipelineCache::RefreshGraphicsKey()', start)
method = branch[start:end]
assert method.count('t8_compute_checkpoint_begin') == 1 and method.count('"get_return"') == 1
fixture = (r/'tests/t3_compute_boundary/fixture.cpp').read_text().replace('// GENERATED_METHOD', method)
(out/'fixture.cpp').write_text(fixture)
source = r/'runtime/switch/source'
run(['aarch64-linux-gnu-gcc', '-std=gnu11', '-O2', '-Wall', '-Wextra', '-Werror', '-c', str(source/'lift_session.c'), '-o', str(out/'session.o')])
run(['clang++-19', '--target=aarch64-linux-gnu', '--gcc-toolchain=/usr', '-fuse-ld=bfd', '-nostdinc++', '-nostdlib++', '-fno-exceptions', '-fno-rtti', '-std=c++17', '-D__SWITCH__', '-O2', '-Wall', '-Wextra', '-Werror', '-I'+str(source), '-I'+str(overlay/'include'), str(out/'fixture.cpp'), str(out/'session.o'), '-Wl,--wrap=write', '-Wl,--wrap=fsync', '-o', str(out/'contract')])
results = []
for i, (mode, expected_rc, expected_phases) in enumerate([
    ('normal', 0, ['post_announce','get_return']),
    ('stop_construct', 71, ['post_announce']),
    ('stop_register', 72, ['post_announce']),
    ('kill_construct', -9, ['post_announce']),
    ('hang_construct', 'timeout', ['post_announce']),
    ('refresh_false', 0, []), ('other_hash', 0, []), ('cache_hit', 0, []),
    ('duplicate', 0, ['post_announce','get_return']),
    ('short_eintr', 0, ['post_announce','get_return']),
    ('write_error', -6, []), ('sync_error', -6, ['post_announce']),
], 1):
    case = out/mode; case.mkdir(exist_ok=True)
    for name in ('fatal.log', 'session.partial'):
        (case/name).unlink(missing_ok=True)
    cmd = ['qemu-aarch64-static', '-L', '/usr/aarch64-linux-gnu', str(out/'contract'), mode, str(i)]
    commands.append(cmd)
    with (case/'qemu.log').open('w') as log:
        try:
            q = subprocess.run(cmd, cwd=case, stdout=log, stderr=subprocess.STDOUT, timeout=2,
                               preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_CORE, (0,0)))
            rc = q.returncode
        except subprocess.TimeoutExpired: rc = 'timeout'
    assert rc == expected_rc, (mode, rc, (case/'qemu.log').read_text())
    text = (case/'fatal.log').read_text()
    identity = 'build=0123456789abcdef0123456789abcdef run=0000000000000001'+f'{i:016x}'
    lines = [line for line in text.splitlines() if line.startswith('T8_COMPUTE ')]
    assert [line.split('phase=')[1].split()[0] for line in lines] == expected_phases, (mode, text)
    assert all(identity in line and 'call=1 pipeline=0x932923548f1' in line for line in lines)
    assert 'RUN_BEGIN '+identity in text and 'RUN_END' not in text
    results.append(dict(mode=mode, rc=rc, phases=expected_phases, status='PASS'))
    print('PASS', mode, 'rc='+str(rc), ','.join(expected_phases), flush=True)
(out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
(out/'results.json').write_text(json.dumps(dict(status='PASS', source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), fixture_sha256=hashlib.sha256((out/'fixture.cpp').read_bytes()).hexdigest(), cases=results, scope='Generated GetComputePipeline body + real lift_session under AArch64 QEMU; seam replaces Vulkan/ComputePipeline dependencies, no NVK/Horizon'), indent=2)+'\n')
print('PASS 12 QEMU cases; unchanged PC fallback; 2 fsync checkpoints before constructor and before return')

if a.switch_results:
    rows = json.loads(a.switch_results.read_text())
    row = next(x for x in rows if x['source'].endswith('/vk_pipeline_cache.cpp'))
    old_root, _ = row['source'].split('/out/candidate10-overlay/', 1)
    cmd = [x.replace(old_root+'/out/candidate10-overlay', str(overlay)).replace(old_root, str(r)) for x in row['command']]
    cmd[cmd.index('-o')+1] = str(out/'vk_pipeline_cache.o')
    with (out/'devkita64.log').open('w') as log:
        run(cmd, stdout=log, stderr=subprocess.STDOUT)
    obj = out/'vk_pipeline_cache.o'
    asm = subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump', '-d', str(obj)], text=True)
    (out/'devkita64.asm').write_text(asm)
    for forbidden in ('tpidr_el0', 'tpidr2_el0', 'gcspr_el0', 'cntvct_el0', 'axflag', 'xaflag'):
        assert forbidden not in asm.lower(), forbidden
    nm = subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm', str(obj)], text=True)
    (out/'devkita64.nm').write_text(nm)
    for name in ('lift_session_build', 'lift_session_run', 'lift_session_append_fatal'):
        assert ' U '+name in nm, name
    (out/'devkita64-result.json').write_text(json.dumps(dict(status='PASS', sha256=hashlib.sha256(obj.read_bytes()).hexdigest(), scope='Full generated vk_pipeline_cache.cpp, exact NRO10 receipt flags; forbidden ISA and C session symbols checked'), indent=2)+'\n')
    (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    print('PASS devkitA64 full vk_pipeline_cache.cpp + ISA + C journal symbols')
