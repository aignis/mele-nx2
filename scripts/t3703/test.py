"""Compile the T3696 bridge OFF then ON into one cache slot; freeze both."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'build/noncorpus'))
from freeze import freeze_unit, sha

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--repo', type=Path, default=Path('/mnt/v/masseffect/me1-sw2'))
ap.add_argument('--output', type=Path, required=True)
a = ap.parse_args()
assert not a.output.exists(), 'fresh evidence required'
a.output.mkdir(parents=True)
cache = Path('/tmp/me1-build/t3703')
cache.mkdir(parents=True, exist_ok=True)
obj = cache / 'bridge.o'
receipt = cache / 'bridge.receipt.json'
dep = cache / 'bridge.d'
rows = {}
for mode in ['off', 'on']:
    e = a.repo / 'out/t3696' / mode / 'control'
    manifest = json.loads((e / 'configured-inputs.json').read_text())
    unit = next(u for u in manifest['units'] if u['name'] == 'lift_videocore_bridge.o')
    original = json.loads((e / 'receipts/lift_videocore_bridge.o.receipt.json').read_text())
    invoke = list(unit['invoke'])
    for option, value in [('--object', obj), ('--output-receipt', receipt), ('--depfile', dep)]:
        invoke[invoke.index(option) + 1] = str(value)
    split = invoke.index('--')
    command = invoke[split + 1:]
    command[command.index('-o') + 1] = str(obj)
    command[command.index('-MF') + 1] = str(dep)
    invoke = invoke[:split + 1] + command
    with (a.output / (mode + '.log')).open('w') as stream:
        subprocess.run(invoke, cwd=original['cwd'], stdout=stream, stderr=subprocess.STDOUT, check=True)
    assert sha(obj) == original['object']['sha256']
    destination = a.output / mode
    destination.mkdir()
    rows[mode] = freeze_unit(dict(unit, object=str(obj), receipt=str(receipt), variable_object=True), destination)
    assert rows[mode]['preserved']
assert rows['off']['object_sha256'] != rows['on']['object_sha256']
assert sha(obj) == rows['on']['object_sha256']
for row in rows.values():
    assert sha(row['object']) == row['object_sha256']
    assert sha(row['path']) == row['sha256']
    assert json.loads(Path(row['path']).read_text())['object']['sha256'] == row['object_sha256']
(a.output / 'result.json').write_text(json.dumps(dict(status='PASS_OFF_THEN_ON_PRESERVED', rows=rows), indent=2) + '\n')
print('PASS: OFF and ON compiled into same slot; both originals recoverable by hash and linked to sealed receipts')
