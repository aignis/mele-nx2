"""Recheck frozen PC evidence without running the GPU or modifying build inputs."""
from pathlib import Path
import argparse, hashlib, json, re, subprocess
p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, default=Path('out/e3-compute-cache-review-resume'))
a = p.parse_args()
r = Path(__file__).resolve().parents[1]
doc = r / 'docs/upstream-compute-cache.json'
d = json.loads(doc.read_text())
checks = []
def check(path, expected):
    f = Path(path)
    actual = hashlib.sha256(f.read_bytes()).hexdigest() if f.is_file() else None
    checks.append(dict(path=str(f), expected=expected, actual=actual, passed=actual == expected))
def walk(x):
    if isinstance(x, dict):
        if 'path' in x and 'sha256' in x:
            check(x['path'], x['sha256'])
        for key in ['source', 'object', 'response']:
            if key in x and key + '_sha256' in x:
                check(x[key], x[key + '_sha256'])
        for v in x.values(): walk(v)
    elif isinstance(x, list):
        for v in x: walk(v)
walk(d)
gate = r / 'out/e3-compute-cache-gate-original-metadata-v6'
rows = json.loads((gate / 'results.json').read_text())
assert len(rows) == 6 and all(row['passed'] for row in rows)
for row in rows:
    assert row['exit'] == row['expected_exit']
    assert row['marker'] in Path(row['log']).read_text()
log = (gate / 'positive/run.txt').read_text()
pages, events = set(), []
for address, size, permissions, fence in re.findall(r'PROTECT guest=0x([0-9a-f]+) bytes=(\d+) perms=(\d+) fence=(\d+)', log):
    address, size = int(address, 16), int(size)
    assert int(permissions) == 1 and int(fence) == 0
    span = set(range(address, address + size, 4096))
    assert not span & pages
    pages |= span
    events.append(dict(address=address, bytes=size, permissions=1))
expected = set(range(0x7cb68000, 0x7cb68000 + 0x7f8000, 4096)) | set(range(0x7c370000, 0x7c370000 + 0x7f8000, 4096))
assert pages == expected and len(events) == 6
assert all(x['passed'] for x in checks), [x for x in checks if not x['passed']]
result = dict(source_revision=subprocess.check_output(['git', '-C', str(r), 'rev-parse', 'HEAD'], text=True).strip(),
              command=['python', 'scripts/audit_f952_compute_checkpoint.py', '--out', str(a.out)],
              gpu_reexecuted=False, checks=checks, all_manifest_hashes_match=True,
              gate_cases=len(rows), protect_events=events, distinct_pages=len(pages),
              exact_protect_coverage=True, limits='Existing immutable-fixture PC bank only; audit permissions, no OS page fault protection; host boundary fences simulated; no Switch execution')
a.out.mkdir(parents=True, exist_ok=True)
(a.out / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
print(f"CHECKPOINT_AUDIT_PASS hashes={len(checks)} gate_cases={len(rows)} protect_pages={len(pages)} gpu_reexecuted=0")
