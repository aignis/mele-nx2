"""Read-only R0 feasibility audit. Never executes, maps or repairs a capture.

Run with Python on Windows: audit.py --root V:/masseffect/me1-sw2
Evidence is written only to out/t3437. Historical capture payloads are not read.
"""
import argparse
import datetime
import hashlib
import json
import struct
from pathlib import Path
import subprocess

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, required=True)
p.add_argument('--reuse-inventory', action='store_true', help='Reuse this task inventory; retain its recorded scope/errors')
a = p.parse_args()
R = a.root.resolve()
W = Path(__file__).resolve().parents[2]
O = R / 'out/t3437'
O.mkdir(exist_ok=True)
BASE = '506238816c9fae32768354fa0b1a5591f562cff0'
VARIANT = '56cc5f4a178cfd8f82dda77f9783386bd40e21f0'

def sha(path):
    d = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            d.update(b)
    return d.hexdigest()

def blob(commit, path):
    return subprocess.check_output(['git', '-C', str(W), 'show', commit + ':' + path])

def native(path):
    return R / path.replace('\\', '/').split('/masseffect/me1-sw2/', 1)[1]

evidence = []
def read_json(rel):
    q = R / rel
    evidence.append(dict(path=rel, sha256=sha(q)))
    return json.loads(q.read_text(encoding='utf-8-sig'))

coverage = read_json('out/t3410/coverage.json')
origin = read_json('out/t3415/receipt.json')
equiv = read_json('out/t3403/receipt.json')
contract = read_json('out/t2736/contract.json')
selection = read_json('out/t3264/link-selection.json')['selected']['switch']
platform_receipt = read_json('out/t2309-f3/lift_hle_platform.o.receipt.json')
objects = []
for path, digest in selection.items():
    if path.endswith(('/sw_gnm_driver.o', '/lift_hle_platform.o', '/lift_videoout.o')):
        q = native(path)
        actual = sha(q)
        assert actual == digest, q
        objects.append(dict(path=path, sha256=actual, matches_T3264_selection=True))
assert len(objects) == 3
platform_source = R / 'out/t2309-f3/source/runtime/switch/source/lift_hle_platform.c'
source_rows = [s for s in platform_receipt['sources'] if s.get('git_path', '').endswith('lift_hle_platform.c')]
assert len(source_rows) == 1
s = source_rows[0]
assert sha(platform_source) == s['sha256_before'] == s['sha256_after'] == s['git_blob_sha256']
assert hashlib.sha256(blob(s['commit'], s['git_path'])).hexdigest() == sha(platform_source)
text = platform_source.read_text()
sh = text[text.index('int64_t sh('):text.index('/* Host-bench replacement')]
assert 'return -1;' in sh and 'fopen' not in sh and 'open(' not in sh
evidence.append(dict(path=str(platform_source), sha256=sha(platform_source), source_receipt=s, sh=sh))
writer_source = R / 'out/t2309-f3/source/runtime/bare/gnm/gnm_driver.c'
writer = writer_source.read_text()
start = writer.index('static void full_capture(')
end = writer.index('static void submit_locked(', start)
assert '#define FULLCAP_AT 150' in writer
assert 'i < count && i < 16' in writer
assert 'uint64_t ranges[4][2]' in writer[start:end]
assert 'sh(0x01, ob)' in writer[start:end]
evidence.append(dict(path=str(writer_source), sha256=sha(writer_source), writer=writer[start:end],
                     binding='Snapshot inspected, not independently source-to-selected-object accredited by this audit'))

# Enumerate existing files, reading at most 128 header bytes per candidate.
# No historical command/payload reads, replay or new capture generation.
known = {str(native(x['path'])).lower(): x for x in coverage}
files, errors, count = [], [], 0
paths = []
if not a.reuse_inventory:
    # rg enumerates faster than os.walk on the canonical Windows volume.
    scan = subprocess.run(['rg', '--files', '--hidden', '--no-ignore', str(R/'out'),
        '-g', '!.git', '-g', '!node_modules', '-g', '*.me1cap', '-g', '*.partial',
        '-g', 'r0v3*.bin', '-g', '*.r0v3', '-g', '*.cpv3'], capture_output=True, text=True, encoding='utf-8')
    if scan.returncode not in (0, 1):
        errors.append(scan.stderr)
    paths = [Path(s) for s in scan.stdout.splitlines()]
for q in paths:
    folder, names = q.parent, [q.name]
    for name in names:
        count += 1
        q = Path(folder) / name
        if q.suffix.lower() not in ('.me1cap', '.partial', '.bin', '.r0v3', '.cpv3'):
            continue
        try:
            with q.open('rb') as f:
                header = f.read(128)
            if not (header.startswith(b'ME1FRAME') or header.startswith(b'ME1CPv3')):
                continue
            old = known.get(str(q).lower())
            files.append(dict(path=str(q), bytes=q.stat().st_size, header_sha256=hashlib.sha256(header).hexdigest(),
                              format='ME1FRAME' if header.startswith(b'ME1FRAME') else 'ME1CPv3',
                              version=struct.unpack_from('<I', header, 8)[0],
                              historical_path=old is not None,
                              historical_size_matches=old['file_bytes'] == q.stat().st_size if old else None,
                              coverage_inherited=False,
                              header_declaration=header[88:128].rstrip(b'\0').decode(errors='replace') if header.startswith(b'ME1CPv3') else None))
        except OSError as e:
            errors.append(str(e))
if a.reuse_inventory:
    inv = json.loads((O / 'inventory.json').read_text())
    count, files, errors = inv['files_enumerated'], inv['captures'], inv['errors']
    for row in files:
        if 'version' not in row:
            with Path(row['path']).open('rb') as f:
                row['version'] = struct.unpack_from('<I', f.read(12), 8)[0]
    (O / 'inventory.json').write_text(json.dumps(inv, indent=2))
else:
    (O / 'inventory.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), files_enumerated=count, captures=files, errors=errors), indent=2))

# Bound the proposed exception to the exact GC-log-only source delta.
path = 'renderer/base133/layers/01/buffer_cache.cpp'
base, variant = blob(BASE, path), blob(VARIANT, path)
prefix = b'#ifndef T3363_SKIP_GC_LOG\n#define T3363_SKIP_GC_LOG 0\n#endif\n'
assert variant.startswith(prefix)
rest = variant[len(prefix):]
log = (b'    if (count) std::fprintf(stderr, "T292_GC blocks_before=%llu retired=%llu count=%u tick=%llu\\n",\n'
       b'        (unsigned long long)before, (unsigned long long)retired, count,\n'
       b'        (unsigned long long)scheduler.CurrentTick());\n')
guarded = b'#if !T3363_SKIP_GC_LOG\n' + log + b'#endif\n'
assert rest.count(guarded) == 2
assert rest.replace(guarded, log) == base
gc = read_json('out/t3363/receipt.json')
for row in gc['objects']:
    assert sha(native(row['path'])) == row['sha256']
    assert sha(native(row['receipt'])) == row['receipt_sha256']
    asm = R / ('out/t3363/gc-variant-' + str(row['enabled']) + '.txt')
    evidence.append(dict(path=str(asm), sha256=sha(asm)))
    assert ('fprintf' in asm.read_text()) == (row['enabled'] == 0)

getter = blob(BASE, 'renderer/base133/base/video_core/renderer_vulkan/vk_master_semaphore.h')
assert b'return current_tick.load(std::memory_order_acquire);' in getter
evidence.append(dict(commit=BASE, path='renderer/base133/base/video_core/renderer_vulkan/vk_master_semaphore.h', sha256=hashlib.sha256(getter).hexdigest(), finding='Removed CurrentTick argument is an acquire load, not proven synchronization-free'))
proposal = dict(status='PROPOSED_NOT_APPROVED_NOT_EXECUTED', parent_variant=VARIANT, variant='T3363-GC-log-preserve-acquire (proposed delta, not implemented)', switch='T3363_SKIP_GC_LOG=1 only after acquire-preserving repair',
    scope='Only the two guarded GC fprintf blocks. No Blackbox, waits, tickets, copy policy, dirty/cache logic or renderer upgrade.',
    existing_proof='Exact source reconstruction after removing guards; preserved OFF/ON objects and receipts hash-verified; saved GC disassembly differs in fprintf presence. Existing T3363 also removes an acquire load and is NOT eligible unchanged.',
    required_repair='In both GC implementations retain scheduler.CurrentTick() exactly once under the original if(count), before the optional fprintf; pass that tick to the log when enabled. No unconditional acquire, removed acquire or duplicate load.',
    required_before_delivery=[
        'Verify original count-conditional CurrentTick acquire is retained, no extra acquire or write, and stderr has no functional protocol consumers; reject any removed synchronization or functional diagnostic work.',
        'Compare full relocation-normalized GC object control/data flow outside the log and pure argument preparation; reject unexplained differences.',
        'Clean isolated link on F4-V1+T2592: only audited object change, hash-selection and ABI/header coherence, existing QEMU dirty/cache/lifetime tests, check_nro and final ISA; stop on mismatch.',
        'After explicit approval only: one bounded autonomous A/B session, same save/camera/clocks, visible progress and automatic exit, no combined acquisition NRO; reject visual corruption, abort, timeout or dirty/cache error.',
        'Report ms per publication until new frames are accredited; no FPS or performance acceptance from this static audit.'],
    time_bounds='At most 45 min local validation after approval, otherwise park. Physical acceptance at most one A/B session after separate authorization.',
    limits=['No R0 PASS, full Vulkan equivalence or F4-22 reproduction.',
            'Removing fprintf can change scheduling; static equality cannot establish race freedom.',
            'Not transferable to Blackbox removal, synchronization/copy changes, N3.1 or renderer upgrades.',
            'No NRO, upload or physical run authorized/executed by T3437.'])
(O / 'proposal.json').write_text(json.dumps(proposal, indent=2))
fixtures = []
for rel, task in [('t2546/bridge-temporal.me1cap.partial', 't2546'), ('t2554/frame.partial', 't2554'), ('t2554/bridge-frame.partial', 't2554'), ('t2559/frame.partial', 't2559')]:
    q = R/'out'/rel
    doc = read_json('out/'+task+'/receipt.json')
    artifact = doc['artifacts'][q.name]
    expected = artifact['sha256'] if isinstance(artifact, dict) else artifact
    assert sha(q) == expected
    fixtures.append(dict(path=str(q), sha256=expected, version=2, status=doc['status'],
                         classification='controlled partial writer/decoder fixture, not physical F4 control'))
result = dict(task='T3437', utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
    status='R0_NOT_AVAILABLE_WITH_EXISTING_RESOURCES', inventory_sha256=sha(O / 'inventory.json'),
    inventory=dict(files_enumerated=count, captures=len(files), frame_v1=sum(x['format']=='ME1FRAME' and x['version']==1 for x in files),
                   frame_v2=sum(x['format']=='ME1FRAME' and x['version']==2 for x in files),
                   cp_v3=sum(x['format']=='ME1CPv3' for x in files), new_frame_paths=[x['path'] for x in files if x['format']=='ME1FRAME' and not x['historical_path']], errors=errors),
    selected_objects=objects, evidence=evidence, additional_v2_fixtures=fixtures,
    historical_findings=dict(static_sync_passing=sum(x['passes_static_sync_coverage'] for x in coverage),
                             fixture_family_hash=origin['captures'][0]['sha256'], missing_eop_bytes=equiv['resource_summary']['missing_eop_bytes']),
    blockers=['Existing 55-snapshot inventory has no executable static-sync candidate; provenance audit identifies synthetic null-label HLE family among five covered snapshots.',
              'T3264/F4-selected semihosting provider always fails: full_capture cannot open output. Host read-only FIOS provider does not replace sh().',
              'Snapshot writer has four fixed ranges and up to sixteen submits at submit 150; no coherent checkpoint or versioned CPU/GPU resource consumption.',
              'ME1CPv3 is explicitly CP-only: no full initial checkpoint, resource/shader/image versions or GPU completion. Even closed files cannot establish R0.',
              'Corrected native replay still has partial F4 source/object/platform equivalence, no paired F4 golden and no F4-22 reproduction.'],
    no_capture_replayed=True, no_rebuild=True, no_synthetic_resources=True, proposal_sha256=sha(O/'proposal.json'),
    source_only_gate=dict(base=BASE, variant=VARIANT, path=path, exact_guard_only_delta=True, guarded_blocks=2),
    limits=['Inventory covers me1cap, partial, r0v3*.bin, r0v3 and cpv3 under out/; excludes archives, arbitrary renamed bins, other extensions and WSL-only files.',
            'Inventory identifies formats by headers, not complete content auditing; no coverage inherited by path/size/header hash.',
            'Historical findings cited by hash, not rerun or upgraded.',
            'Unreadable directories/files or newly discovered ME1FRAME require review before claiming inventory closure.'])
(O / 'receipt.json').write_text(json.dumps(result, indent=2))
print(json.dumps(dict(status=result['status'], inventory=result['inventory'], proposal=proposal['status'])))
