from pathlib import Path
import subprocess, json, hashlib, re

R = Path(__file__).resolve().parents[2]
E = Path(__file__).parent / 'evidence'
N = '31-ME1-30-bootfloor-gc'
B = R / 'runtime/switch' / ('build-' + N)
elf = B / (N + '-nx2.elf')
nro = R / 'runtime/switch' / (N + '.nro')
sdk = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def run(c, n):
    p = subprocess.run(list(map(str, c)), capture_output=True, text=True)
    out = ('\n'.join(l for l in p.stdout.splitlines() if any(x in l for x in [
        't196_', 't272_', 't290_', 't305_', 'T249', 'T209', 'T292', 'T31', 'M2', '__wrap_malloc', 'lift_memory_begin'
    ])) if n == 'symbols' else p.stdout) + p.stderr
    (E / (n + '.log')).write_text(out)
    assert p.returncode == 0, (n, p.stderr)
    return p.stdout

run(['python3', R / 'scripts/check_nro.py', nro, elf], 'check-nro')
run(['python3', R / 'scripts/t149_check_run_logs.py', '--elf', elf], 'run-link')
if not ((E / 'isa.json').exists() and (E / 'isa-elf.sha256').exists() and (E / 'isa-elf.sha256').read_text().strip() == sha(elf)):
    run(['python3', R / 'scripts/e2_audit_09_isa.py', elf, E / 'isa.json'], 'isa')
    (E / 'isa-elf.sha256').write_text(sha(elf) + '\n')
a = json.loads((E / 'isa.json').read_text())
assert not a['prohibited'] and len(a['observed_sme_sve']) == 25, (len(a['prohibited']), len(a['observed_sme_sve']))

nm = run([sdk + 'nm', '--defined-only', elf], 'symbols')
raw = elf.read_bytes()
for sym in ['t290_memory_sample', 't272_mark', 't305_vma_block_bytes_cb', 't305_gc_record_evicted', 't305_budget_register']:
    assert sym in nm, sym
assert 'lift_memory_begin' not in nm and '__wrap_malloc' not in nm

for x in [
    b'oom_retry', b'T272 build=', b'vma_failure', b'memory_sample',
    b'process_used=', b'vma_block_bytes=', b'effective_budget_bytes=', b'gc_evicted_bytes=',
    b'type0_used=', b'type1_used=', b'type2_used=',
    b'tex_registered=', b'tex_visited=', b'tex_skipped=', b'tex_evicted=',
    b'staging_peak=', b'device_peak=', b'va_peak=', b'staging_fallbacks=',
    b'NRO31_BDA_RANGE', b'T292_BUDGET', b'T292_GC',
]:
    assert x in raw, x
for x in [b'event=create', b'T276', b'MEM schema=1']:
    assert x not in raw, x

sampler = run([sdk + 'objdump', '-d', '--disassemble=sampler_main', elf], 'sampler-disassembly')
assert 't290_memory_sample' in sampler

for func in ['t196_range', 't196_lifetime']:
    d = run([sdk + 'objdump', '-d', '--disassemble=' + func, elf], func + '-disassembly')
    assert 'snprintf' not in d and 'write' not in d

lib = R / 'out/t324/library/libshadps4_videocore_sw2.a'
m = json.loads((E / 'library.json').read_text())
assert sha(lib) == m['archive_sha256']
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
    coverage='check_nro; run paths; ISA 0/25; sampler linked; NRO31 bootfloor/LRU/TextureCache/M1/no-pHeapSizeLimit; 1Hz VMA types 0-2 + TextureCache + staging/device/VA peaks; T276 absent; range/lifetime no formatting or writes; exact27 plus five archive members',
), indent=2) + '\n')
print('PASS static gates', build, sha(nro), flush=True)
