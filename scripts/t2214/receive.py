"""Validate complete E1 delivery and emit response files only; never build or launch.
Usage: python scripts/t2214/receive.py MANIFEST --out NEW_DIRECTORY
Paths in manifest are absolute native paths. Schema: metadata/tasks/T2214/recipe.json.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def validate(m, recipe):
    assert m['schema'] == 1 and m['profiler'] is False and m['parity'] is True
    assert m['generation_id']
    g = m['generator']
    assert re.fullmatch('[0-9a-f]{40}', g['commit']) and g['commit'] == g['remote_commit']
    for key in ['configuration', 'command', 'toolchain']:
        assert g[key]
    assert m['transformations']
    for t in m['transformations']:
        for key in ['commit', 'sha256', 'configuration', 'command']:
            assert t[key]
        assert re.fullmatch('[0-9a-f]{40}', t['commit'])
        assert re.fullmatch('[0-9a-f]{64}', t['sha256'])
    transforms = hashlib.sha256(json.dumps(m['transformations'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    sources = {}
    result = {}
    for target in ['switch', 'thor']:
        data = m['targets'][target]
        rows = data['objects']
        assert len(rows) == 466
        assert len({x['member'] for x in rows}) == 466
        assert set(x['member'] for x in rows) == set(recipe['expected_members'])
        support = data['support']
        assert 'dispatch_gen.o' in [x['member'] for x in support]
        assert len({x['member'] for x in rows + support}) == len(rows + support)
        seen_paths = set()
        for row in rows + support:
            path = Path(row['path'])
            receipt = Path(row['receipt'])
            assert path.is_absolute() and receipt.is_absolute()
            assert str(path.resolve()) not in seen_paths
            seen_paths.add(str(path.resolve()))
            assert sha(path) == row['sha256'] and sha(receipt) == row['receipt_sha256']
            r = json.loads(receipt.read_text())
            assert r['generation_id'] == m['generation_id']
            assert r['generator_commit'] == g['commit']
            assert r['transformations_sha256'] == transforms
            assert r['profiler'] is False and r['target'] == target
            assert r['object_sha256'] == row['sha256'] and r['compile_returncode'] == 0
            assert r['command'] and r['toolchain'] and r['source_sha256']
            if row in rows:
                key = row['member']
                if key in sources:
                    assert sources[key] == r['source_sha256']
                sources[key] = r['source_sha256']
        by_name = {r['member']: r for r in rows}
        result[target] = dict(objects=[by_name[n]['path'] for n in recipe['expected_members']], support=support)
    return result

def main():
    p = argparse.ArgumentParser()
    p.add_argument('manifest', type=Path)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    recipe_path = Path(__file__).resolve().parents[2] / 'metadata/tasks/T2214/recipe.json'
    recipe = json.loads(recipe_path.read_text())
    m = json.loads(a.manifest.read_text())
    result = validate(m, recipe)
    assert not a.out.exists(), 'Refuse overwrite; choose a fresh task output directory'
    a.out.mkdir(parents=True)
    for target, data in result.items():
        (a.out / (target + '-corpus.rsp')).write_text('\n'.join(shlex.quote(x) for x in data['objects']) + '\n')
    (a.out / 'validated-inputs.json').write_text(json.dumps(dict(status='INPUTS_VALIDATED_NOT_LINKED', generation_id=m['generation_id'], manifest_sha256=sha(a.manifest), recipe_sha256=sha(recipe_path), targets=result, pending=recipe['gates']), indent=2) + '\n')
    print('PASS complete new corpus for Switch and Thor; linking and all validation gates pending')

if __name__ == '__main__':
    main()
