"""Verify historical Switch 133 identity without building or changing integration refs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

COMPOSITION = '397a90ed6231fc7f7e61787ab247d828ce6d0403'
BACKFILL = '8f452bd080194cea2837c0ef6a17c31d2d86cfd7'
REMOTE = '31710e967d5bd15e9bf03e89605c57af3f8ee952'

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def verify(root):
    def git(*args):
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL)
    def load(name):
        return json.loads((root / 'out' / name).read_text(encoding='utf-8-sig'))
    candidate = root / 'out/133-savedata-names-prepared'
    receipt = load('133-savedata-names-prepared/receipt.json')
    delivery = load('133-savedata-names-upload/delivery-receipt.json')
    backfill = load('source-provenance-129-131-133/receipt.json')['deliveries']['133']
    physical = load('physical-results-20261201/game133/manifest.sha256.json')
    metrics = load('133-performance-verification/metrics.json')
    checks = []
    def check(name, ok):
        checks.append({'name': name, 'pass': bool(ok)})
    artifacts = {}
    for key in ['NRO', 'ELF']:
        expected = receipt[key]
        path = candidate / expected['name']
        actual = {'name': path.name, 'bytes': path.stat().st_size, 'sha256': sha(path)}
        check(key, actual == expected)
        artifacts[key] = actual
    with (candidate / receipt['NRO']['name']).open('rb') as stream:
        stream.seek(0x40)
        build = stream.read(16).hex()
    check('build_id', build == receipt['build_id'] == delivery['nro']['build_id'] == physical['build'])
    check('upload_identity', artifacts['NRO']['sha256'] == delivery['nro']['sha256'] and artifacts['NRO']['bytes'] == delivery['nro']['remote_size'])
    check('historical_composition', receipt['composition_commit'] == COMPOSITION == backfill['original_composition_commit'])
    check('backfill_commit', backfill['source_backfill_commit'] == BACKFILL)
    sources = []
    for entry in backfill['sources']:
        compiled = root / entry['compiled_input_path']
        blob = git('show', BACKFILL + ':' + entry['git_path'])
        actual = sha(compiled)
        blob_hash = hashlib.sha256(blob).hexdigest()
        check('source:' + entry['git_path'], actual == blob_hash == entry['compiled_input_sha256'])
        sources.append({'path': entry['git_path'], 'input': entry['compiled_input_path'], 'sha256': actual, 'blob_sha256': blob_hash})
    files = []
    for entry in physical['files']:
        relative = entry['remote'].removeprefix('/me1/runs/')
        path = root / 'out/physical-results-20261201/game133/me1/runs' / relative
        actual = sha(path)
        check('physical:' + relative, path.stat().st_size == entry['bytes'] and actual == entry['sha256'])
        files.append({'path': relative, 'bytes': path.stat().st_size, 'sha256': actual})
    runs = []
    for run, data in metrics['runs'].items():
        path = root / data['path']
        text = (path / 'emergency.log').read_text(errors='replace')
        check('run_identity:' + run, 'RUN_BEGIN build=' + build + ' run=' + run in text)
        runs.append({'run': run, 'path': data['path'], 'normandy_window': data['normandy_steady_window']})
    tree = git('ls-tree', '-r', '--name-only', BACKFILL).decode().splitlines()
    nonpublic = [p for p in tree if Path(p).suffix.lower() in {'.nro', '.elf', '.o', '.a', '.ps4sav', '.bin'}]
    result = {
        'task': 'T1955', 'status': 'IDENTITY_VERIFIED_CONSOLIDATION_NOT_ACCREDITED',
        'composition_commit': COMPOSITION, 'effective_savedata_commit': BACKFILL,
        'integration_local_before': git('rev-parse', 'integration/me1').decode().strip(),
        'integration_remote_observed': REMOTE,
        'remote_vs_backfill_commits': git('rev-list', '--left-right', '--count', REMOTE + '...' + BACKFILL).decode().strip(),
        'remote_vs_backfill_changed_paths': len(git('diff', '--name-only', REMOTE, BACKFILL).decode().splitlines()),
        'artifacts': artifacts, 'build_id': build, 'effective_savedata_sources': sources,
        'repositories_as_declared_at_delivery': delivery['delivery_branches']['repositories'],
        'historical_cpu_provenance': load('t1950-publication/historical-compiler-provenance.json'),
        'runtime_object_hashes': receipt['runtime'], 'archive_hashes': receipt['effective_archives'],
        'corpus_object_hashes': receipt['corpus'], 'build_input_configs': receipt['configs'],
        'preset': load('133-savedata-names-prepared/test-preset.json'),
        'physical_files': files, 'runs': runs,
        'nonpublic_candidate_tree_paths': nonpublic,
        'blockers': [
            'No single commit is accredited as complete effective sources of historical 133: 65 runtime objects were inherited by hash; nine savedata sources alone have backfilled blob equality.',
            '464 other corpus objects and preserved functions in code_008/code_111 lack full original generator/version/options attribution; game-derived corpus is excluded from public Git.',
            'Renderer archives were inherited by hash with layered snapshots; reference source tree is not a certified source-to-archive reconstruction.',
            'Historical source branch diverges by hundreds of commits; direct merge is outside task scope and candidate tree includes excluded binary artifacts.',
            'Physical logs link build IDs to upload receipt, not a remote hash of the running executable; Normandy labels use existing telemetry analysis, not a recorded level identity.',
            'Historical build-input configuration is retained, but a complete contemporaneous SD configuration snapshot is not accredited.',
        ],
        'unchanged': ['integration/me1', 'working tree', 'E1/Thor refs', 'historical refs', 'NRO/ELF'],
        'checks': checks,
    }
    result['all_identity_checks_pass'] = all(c['pass'] for c in checks)
    return result

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.root)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(result['status'], 'checks', len(result['checks']), 'pass', result['all_identity_checks_pass'])
    raise SystemExit(0 if result['all_identity_checks_pass'] else 1)
