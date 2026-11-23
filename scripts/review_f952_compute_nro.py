"""WSL post-build provenance and static controls; never upload or execute ARM code."""
from pathlib import Path
import argparse, difflib, hashlib, json, re, struct, subprocess, sys
from patch_replay_libgcc import patch
from f952_compute_overlay_checks import verify_effective
p = argparse.ArgumentParser()
p.add_argument('--build', type=Path, required=True)
a = p.parse_args()
r = Path(__file__).resolve().parents[1]
b = a.build.resolve()
assert r / 'out' in b.parents
out = b / 'review'
out.mkdir(exist_ok=True)
def record(path):
    path = Path(path)
    return dict(path=str(path), bytes=path.stat().st_size, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
result = json.loads((b / 'results.json').read_text())
assert not result['switch_executed'] and result['guest_translation_on_ARM64']
units = result['compile_units']
for unit in units:
    assert '/mnt/c/src/shadPS4/src/' not in unit['source'], 'modern internal source in native closure'
    assert unit['exit'] == 0
    assert record(unit['source'])['sha256'] == unit['sha256']
    assert record(unit['object'])['sha256'] == unit['object_sha256']
link = json.loads((b / 'link-command.json').read_text())
assert set(x['object'] for x in units).issubset(link)
assert all(not x.endswith('.lib') for x in link)
# GNU map identifies loaded inputs and members selected before section GC.
maptext = (b / 'ME1-CACHE-F952.map').read_text()
loaded = sorted(set(re.findall(r'^LOAD (.+)$', maptext, re.M)))
archives = sorted(set(re.findall(r'(/[^\s()]+\.a)\(([^)]+)\)', maptext)))
assert archives and loaded, 'link-map input provenance unavailable'
linker_generated_inputs=[x for x in loaded if x=='linker stubs']
inputs = sorted((set(loaded)-set(linker_generated_inputs)) | {lib for lib, member in archives})
assert all(Path(x).is_file() for x in inputs), [x for x in inputs if not Path(x).is_file()]
librows = [record(x) for x in inputs]
# Record generated adapters and headers in addition to their complete diff.
adapters = [record(x) for x in sorted((b / 'include').rglob('*')) if x.is_file()]
adapters += [record(b / name) for name in ['adaptations.patch', 'f952_compute_cache_probe.cpp', 'f952_compute_platform.cpp', 'srt_inline_portable.cpp']]
snapshot = r / 'out/e3-nonsparse-source/source-manifest.json'
originals = json.loads(snapshot.read_text())
effective_checks = verify_effective(b)
# The base adaptations.patch precedes the Horizon edits: export the final overlay too.
source_root = r / 'out/e3-nonsparse-source/coherent/src'
patch_lines = []
original_cpp = {}
for original in source_root.rglob('*.cpp'): original_cpp.setdefault(original.name, []).append(original)
for generated in [*sorted((b / 'include').rglob('*.h')), *sorted(b.glob('*.cpp'))]:
    if b / 'include' in generated.parents:
        rel = generated.relative_to(b / 'include')
        original = source_root / rel
    elif generated.name == 'srt_inline_portable.cpp':
        original = source_root / 'shader_recompiler/ir/passes/flatten_extended_userdata_pass.cpp'
    elif generated.name in ['f952_compute_cache_probe.cpp', 'f952_compute_platform.cpp']:
        original = r / 'renderer/offscreen' / generated.name
    else:
        matches = original_cpp.get(generated.name, [])
        assert len(matches) == 1, generated
        original = matches[0]
    old = original.read_text(encoding='utf-8-sig') if original.is_file() else ''
    new = generated.read_text(encoding='utf-8-sig')
    patch_lines.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True), fromfile=str(original), tofile=str(generated)))
(out / 'effective-arm-overlay.patch').write_text(''.join(patch_lines))
assert originals['commit'] == result['upstream_revision']
# Source manifest is the historical snapshot, not an assertion that external deps are historical.
checks = []
def gate(name, files, expected, marker, flags=()):
    cmd = [sys.executable, str(r / 'scripts/check_nro.py'), *map(str, files), *flags]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    log = out / (name + '.txt')
    log.write_text(proc.stdout + proc.stderr)
    assert proc.returncode == expected and marker in proc.stdout, name
    checks.append(dict(case=name, command=cmd, exit=proc.returncode, expected_exit=expected, marker=marker, log=record(log), passed=True, ARM_executed=False))
elf, nro = b / 'ME1-CACHE-F952-patched.elf', b / 'ME1-CACHE-F952.nro'
original_elf = (b / 'ME1-CACHE-F952.elf').read_bytes()
assert patch(bytearray(original_elf)) == elf.read_bytes(), 'final ELF differs from guarded libgcc patch'
patched_bytes = elf.read_bytes()
changed_words = [i for i in range(0, len(original_elf), 4) if original_elf[i:i+4] != patched_bytes[i:i+4]]
assert len(changed_words) == 5

gate('positive', [nro, elf], 0, 'RESULT: PASS', ['--title', 'ME1-CACHE-F952', '--author', 'me1-sw2', '--version', '0.1'])
gate('wrong-title', [nro], 1, 'RESULT: FAIL', ['--title', 'WRONG-TITLE'])
data = bytearray(elf.read_bytes())
struct.pack_into('<H', data, 0x12, 62)
wrong = out / 'wrong-machine.elf'
wrong.write_bytes(data)
gate('wrong-machine', [wrong], 1, 'machine=62')
data = bytearray(nro.read_bytes())
offset = data.find(b'OUN0')
assert offset >= 0 and struct.unpack_from('<I', data, offset + 4)[0] == 2
struct.pack_into('<I', data, offset + 4, 1)
wrong = out / 'wrong-platform.nro'
wrong.write_bytes(data)
gate('wrong-platform', [wrong], 1, 'platform=1')
# Confirm final linked ARM definitions, rather than merely matching source names.
nm = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
cmd = [nm, '--demangle', '--defined-only', str(elf)]
proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
(out / 'native-symbols.txt').write_text(proc.stdout)
required = ['Shader::TranslateProgram(', 'Shader::Backend::SPIRV::EmitSPIRV(', 'Vulkan::Rasterizer::DispatchDirect(', 'Vulkan::PipelineCache::GetComputePipeline(', 'VideoCore::BufferCache::ObtainBuffer(', 'AmdGpu::Liverpool::ProcessGraphics(']
assert all(x in proc.stdout for x in required)
assert 'Xbyak::CodeGenerator' not in proc.stdout
main = (b / 'f952_compute_cache_probe.cpp').read_text()
for marker in ['CACHE_RUN', 'armGetSystemTick', 'req.r.f.close()', 'CACHE_CLOSE', 'stdout_closed', 'stderr_closed', 'fsdevUnmountDevice', 'guest.Result()', 'raster.ReadMemory', 'QUEUE family=', 'CACHE_DEVICE']:
    assert marker in main, marker
assert result['build_id'].encode() in elf.read_bytes()
assert b'E3-F952-CACHE-WIP-v1' not in elf.read_bytes()
assert b'CACHE_CAPS queried_bda=' in elf.read_bytes()
assert 'consoleInit' not in proc.stdout
assert 'CACHE_CAPS' in main
assert 'CACHE_PASS' in main and 'CACHE_BACKEND_CLOSED' in main
summary = dict(build_id=result['build_id'], switch_executed=False, uploaded=False,
    source_revision=result['source_revision'], upstream_revision=result['upstream_revision'],
    compile_units=units, link_command=link, linker_inputs=librows, linker_generated_inputs=linker_generated_inputs,
    selected_archive_members=[dict(archive=x, member=y) for x, y in archives],
    archive_member_scope='Selected inputs before --gc-sections; map retains discarded sections. No claim all selected bytes survive.',
    tool_files=[record(x) for x in [r/'scripts/build_f952_compute_nro.py',r/'scripts/f952_compute_cache_overlay.py',r/'scripts/f952_checked_source.py',r/'scripts/f952_compute_overlay_checks.py',r/'scripts/f952_inline_srt_portable.py',r/'scripts/patch_replay_libgcc.py',r/'scripts/check_nro.py',r/'scripts/package_f952_compute_nro.py',Path(__file__),Path('/opt/devkitpro/libnx/switch.specs'),Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++')]], generated_adapters=adapters, effective_overlay_checks=effective_checks, effective_overlay_diff=record(out / 'effective-arm-overlay.patch'), libgcc_changed_words=changed_words, upstream_snapshot_manifest=record(snapshot),
    files=[record(b / x) for x in ['ME1-CACHE-F952.elf', 'ME1-CACHE-F952-patched.elf', 'ME1-CACHE-F952.nro', 'ME1-CACHE-F952.map', 'link-command.json', 'post-link.txt', 'compiler-version.txt', 'static.txt', 'results.json', 'source-rewrite-audit.json', 'effective-overlay-checks.json', 'build-environment.json']],
    static_controls=checks, native_symbols=record(out / 'native-symbols.txt'), required_native_symbols=required,
    limits='Static controls only. ARM functional positive/negatives, effective device capabilities/subgroup, GuestMemory readback and closure marker require console execution. PC d08f452 evidence is separate. External dependencies identified by actual bytes, not claimed as historical f952 submodules.')
(out / 'provenance.json').write_text(json.dumps(summary, indent=2) + '\n')
print('NRO_REVIEW_STATIC_PASS', result['build_id'], 'units', len(units), 'link_inputs', len(librows), 'controls', len(checks))
