from pathlib import Path
import subprocess, json, hashlib, re

R = Path(__file__).resolve().parents[2]
E = Path(__file__).parent / 'evidence'
N = '33-ME1-32-devicelost-isolator'
B = R / 'runtime/switch' / ('build-' + N)
elf = B / (N + '-nx2.elf')
nro = R / 'runtime/switch' / (N + '.nro')
sdk = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def run(c, n):
    p = subprocess.run(list(map(str, c)), capture_output=True, text=True)
    out = ('\n'.join(l for l in p.stdout.splitlines() if any(x in l for x in [
        't196_', 't272_', 't290_', 't305_', 't33_', 'T249', 'T209', 'T292', 'T31', 'T32', 'T33', 'M2', '__wrap_malloc', 'lift_memory_begin'
    ])) if n == 'symbols' else p.stdout) + p.stderr
    (E / (n + '.log')).write_text(out)
    assert p.returncode == 0, (n, p.stderr)
    return p.stdout

# Source invariant assertions
ms_src = (R / 'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_master_semaphore.cpp').read_text()
assert 'ASSERT_MSG(!T249::recovering' not in ms_src
buf_src = (R / 'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer.cpp').read_text()
assert 'M2::Snapshot(allocator,"destroy")' not in buf_src
drain_hdr = (R / 'renderer/switch_videocore/diagnostics/t32_drain.h').read_text()
for tok in ['64ull<<20', 'bind_epoch', 'Trigger=1536ull<<20', 'Pressure=1792ull<<20', 'Critical=2048ull<<20', 'BufferTrigger=1400ull<<20', 'BufferCritical=1800ull<<20']:
    assert tok in drain_hdr, tok
plat_src = (R / 'renderer/switch_videocore/platform.cpp').read_text()
assert 't33_fatal("upstream_assert"' in plat_src
diag_src = (R / 'renderer/switch_videocore/diagnostics/t196_buffer_diag.cpp').read_text()
assert 't8-fatal.log' in diag_src and 'T33_SUBMIT' in diag_src

run(['python3', R / 'scripts/check_nro.py', nro, elf], 'check-nro')
run(['python3', R / 'scripts/t149_check_run_logs.py', '--elf', elf], 'run-link')
if not ((E / 'isa.json').exists() and (E / 'isa-elf.sha256').exists() and (E / 'isa-elf.sha256').read_text().strip() == sha(elf)):
    run(['python3', R / 'scripts/e2_audit_09_isa.py', elf, E / 'isa.json'], 'isa')
    (E / 'isa-elf.sha256').write_text(sha(elf) + '\n')
a = json.loads((E / 'isa.json').read_text())
assert not a['prohibited'] and len(a['observed_sme_sve']) == 25, (len(a['prohibited']), len(a['observed_sme_sve']))

nm = run([sdk + 'nm', '--defined-only', elf], 'symbols')
raw = elf.read_bytes()
for sym in ['t290_memory_sample', 't272_mark', 't305_vma_block_bytes_cb', 't305_gc_record_evicted', 't305_budget_register', 't33_fatal']:
    assert sym in nm, sym
assert 'lift_memory_begin' not in nm and '__wrap_malloc' not in nm

for x in [
    b'oom_retry', b'T272 build=', b'vma_failure', b'memory_sample',
    b'process_used=', b'vma_block_bytes=', b'effective_budget_bytes=', b'gc_evicted_bytes=',
    b'type0_used=', b'type1_used=', b'type2_used=',
    b'tex_registered=', b'tex_visited=', b'tex_skipped=', b'tex_evicted=',
    b'staging_peak=', b'device_peak=', b'va_peak=', b'staging_fallbacks=',
    b'preventive_drains=', b'preventive_freed=', b'preventive_waits=', b'tex_image_bytes=',
    b'T33_SUBMIT', b't8-fatal.log', b'upstream_assert',
    b'NRO31_BDA_RANGE', b'T292_BUDGET', b'T292_GC',
]:
    assert x in raw, x
for x in [b'event=create', b'event=destroy', b'T276', b'MEM schema=1', b'!T249::recovering']:
    assert x not in raw, x

sampler = run([sdk + 'objdump', '-d', '--disassemble=sampler_main', elf], 'sampler-disassembly')
assert 't290_memory_sample' in sampler

for func in ['t196_range', 't196_lifetime']:
    d = run([sdk + 'objdump', '-d', '--disassemble=' + func, elf], func + '-disassembly')
    assert 'snprintf' not in d and 'write' not in d

lib = R / 'out/t344/library/libshadps4_videocore_sw2.a'
m = json.loads((E / 'library.json').read_text())
assert sha(lib) == m['archive_sha256']
assert 'src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o' in m['changed_members']
maptext = (B / (N + '.map')).read_text()
for member in m['changed_members']:
    assert str(lib) + '(' + member + ')' in maptext, member

build = re.search(r'"([0-9a-f]+)"', (B / 'lift_build_identity.h').read_text())[1]
(E / 'validation.json').write_text(json.dumps(dict(
    status='PASS',
    build=build,
    nro_sha256=sha(nro),
    elf_sha256=sha(elf),
    library_sha256=sha(lib),
    isa_prohibited=len(a['prohibited']),
    isa_observed_sme_sve=len(a['observed_sme_sve']),
    changed_members=m['changed_members'],
    coverage='check_nro; run paths; ISA 0/25; 64MiB drain + bind_epoch; BufferCache 1400/1800 + TextureCache 1536/1792/2048 MiB; 32-submit T33_SUBMIT ring dumped only on ErrorDeviceLost/upstream_assert into t8-fatal.log; vk_master_semaphore without ASSERT(!T249::recovering); 0 destroy/range/lifetime; full 1Hz sample',
), indent=2) + '\n')
print('PASS static gates', build, sha(nro), flush=True)
