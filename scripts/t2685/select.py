"""Reproduce D1b selection using the existing T2581 decoder/emitter; no corpus edits."""
import argparse, hashlib, importlib.util, json, re, subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, default=Path('V:/masseffect/me1-sw2'))
a = p.parse_args()
R = a.root.resolve()
W = Path(__file__).resolve().parents[2]
O = R/'out/t2685'
O.mkdir(parents=True, exist_ok=True)
REV = 'f8e50742'

def blob(rev, path):
    return subprocess.check_output(['git', 'show', rev+':'+path], cwd=W, stderr=subprocess.DEVNULL)

def sha(b):
    return hashlib.sha256(b).hexdigest()

PROFILE_REV = 'c10bce48d59f86ac452f26674e99c6188a6d1173'
profile_bytes = blob(PROFILE_REV, 'metadata/tasks/T2544/profile.json')
profile = json.loads(profile_bytes)
region_bytes = blob(REV, 'tests/t2548/t1190/region.py')
(O/'region.py').write_bytes(region_bytes)
spec = importlib.util.spec_from_file_location('t2685_region', O/'region.py')
region = importlib.util.module_from_spec(spec)
spec.loader.exec_module(region)
exe = R/'out/t2581-calls-02/selected.exe'
image = R/'out/wt-yield/out/lift/guest_image.bin'
selected = []
for entry, filename in [(0x771910, 'code_149.s'), (0x1c49380, 'code_451.s')]:
    source = R/'out/t2354-f41/sources'/filename
    text = source.read_text()
    start = text.index(f'_fn_0x{entry:x}:')
    end = text.find('\n.globl ', start)
    raw = text[start:end if end >= 0 else None]
    pcs = [dict(PC=int(pc, 16), Text=txt) for pc, txt in re.findall(r'// (0x[0-9a-f]+): (.*)', raw)]
    d = O/hex(entry)
    d.mkdir(exist_ok=True)
    (d/'original.s').write_text(raw)
    (d/'pcs.json').write_text(json.dumps(pcs))
    r = subprocess.run([str(exe), str(image), str(d/'pcs.json'), str(d)], capture_output=True)
    (d/'emitter.log').write_bytes(r.stdout+r.stderr)
    assert r.returncode == 0, (entry, r.stderr.decode(errors='replace'))
    rows = json.loads((d/'instructions.json').read_text())
    assert len(rows) == len(pcs)
    sites = {x['PC'] for x in rows}
    segments = region.segments(raw, rows[0]['PC'], rows[-1]['End'])
    flags = []
    for row in rows:
        op = row['Op']
        assert op != 'CALL', 'selected leaf must remain complete'
        if op.startswith('J'):
            m = re.fullmatch(r'J\w+ \.([+-]\d+)', row['Text'])
            assert m and row['End']+int(m[1]) in sites, row
        if op not in ['JMP', 'RET']:
            assert row['End'] in sites, row
        try:
            f = region.flag_contract(dict(row, Args=[]), segments[row['PC']][1], False)
        except region.Rejected as error:
            f = dict(kind='rejected_existing_contract', reason=str(error), source=segments[row['PC']][1])
        flags.append(dict(pc=hex(row['PC']), **{k: sorted(v) if isinstance(v, (set, frozenset)) else v for k,v in f.items()}))
    (d/'flags.json').write_text(json.dumps(flags, indent=2))
    rank, sample = next((i+1, x) for i,x in enumerate(profile['top50']) if x['symbol'] == f'_fn_0x{entry:x}')
    selected.append(dict(entry=hex(entry), rank=rank, samples=sample['samples'], self_percent=sample['percent_all_thread_samples'],
        sampled_cpu_seconds=sample['period']/1e9, instructions=len(rows), calls=0, cfg_closed=True,
        source=str(source.relative_to(R)), source_sha256=sha(source.read_bytes()), body_sha256=sha(raw.encode()),
        opcodes=sorted({x['Op'] for x in rows}), flag_kinds=sorted({x['kind'] for x in flags}),
        outside_unemitted=[x['pc'] for x in flags if x['kind']=='outside_unemitted'],
        rejected_contracts=[dict(pc=x['pc'], reason=x['reason']) for x in flags if 'reason' in x],
        emitted_sha256=sha((d/'historical.c').read_bytes()), decoded_sha256=sha((d/'instructions.json').read_bytes())))
result = dict(task='T2685', profile_sha256=sha(profile_bytes), profile_commit=PROFILE_REV,
    total_samples=profile['total_thread_samples'], selected=selected, samples=sum(x['samples'] for x in selected),
    self_percent=sum(x['self_percent'] for x in selected), sampled_cpu_seconds=sum(x['sampled_cpu_seconds'] for x in selected),
    reused=dict(emitter='out/t2581-calls-02/selected.exe', emitter_sha256=sha(exe.read_bytes()), image_sha256=sha(image.read_bytes()),
        contract_revision=REV, contract_sha256=sha(region_bytes)),
    limits=['Historical C emission and closed CFG are checked here; no new compiled ABI adapter or QEMU bank is claimed.',
        'Self sample share is an upper exposure bound for this Thor profile, not attainable gain or Switch cost.',
        'The new 0x771910 production lowering must explicitly cover its additional opcodes before QEMU acceptance.'])
proof = json.loads(blob(REV, 'metadata/tasks/T2548/proof.json'))
assert selected[1]['emitted_sha256'] == proof['artifacts']['historical.c']
assert selected[1]['instructions'] == 317 and selected[0]['instructions'] == 103
assert [x['pc'] for x in selected[0]['rejected_contracts']] == ['0x771938', '0x771998', '0x7719d9', '0x771a38']
assert result['samples'] == 107 and profile['total_thread_samples'] == 9290
(O/'selection.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
