"""WSL post-build provenance and static controls; never upload or execute ARM code."""
from pathlib import Path
import argparse, hashlib, json, re, struct, subprocess, sys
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
inputs = sorted(set(loaded) | {lib for lib, member in archives})
assert all(Path(x).is_file() for x in inputs), [x for x in inputs if not Path(x).is_file()]
librows = [record(x) for x in inputs]
# Record generated adapters and headers in addition to their complete diff.
adapters = [record(x) for x in sorted((b / 'include').rglob('*')) if x.is_file()]
adapters += [record(b / name) for name in ['adaptations.patch', 'f952_compute_cache_probe.cpp', 'f952_compute_platform.cpp', 'srt_inline_portable.cpp']]
snapshot = r / 'out/e3-nonsparse-source/source-manifest.json'
originals = json.loads(snapshot.read_text())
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
summary = dict(build_id=result['build_id'], switch_executed=False, uploaded=False,
    source_revision=result['source_revision'], upstream_revision=result['upstream_revision'],
    compile_units=units, link_command=link, linker_inputs=librows,
    selected_archive_members=[dict(archive=x, member=y) for x, y in archives],
    archive_member_scope='Selected inputs before --gc-sections; map retains discarded sections. No claim all selected bytes survive.',
    generated_adapters=adapters, upstream_snapshot_manifest=record(snapshot),
    files=[record(b / x) for x in ['ME1-CACHE-F952.elf', 'ME1-CACHE-F952-patched.elf', 'ME1-CACHE-F952.nro', 'ME1-CACHE-F952.map', 'link-command.json', 'post-link.txt', 'compiler-version.txt', 'static.txt', 'results.json']],
    static_controls=checks, native_symbols=record(out / 'native-symbols.txt'), required_native_symbols=required,
    limits='Static controls only. ARM functional positive/negatives, effective device capabilities/subgroup, GuestMemory readback and closure marker require console execution. PC d08f452 evidence is separate. External dependencies identified by actual bytes, not claimed as historical f952 submodules.')
(out / 'provenance.json').write_text(json.dumps(summary, indent=2) + '\n')
print('NRO_REVIEW_STATIC_PASS', result['build_id'], 'units', len(units), 'link_inputs', len(librows), 'controls', len(checks))
