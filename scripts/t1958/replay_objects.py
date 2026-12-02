"""Verify recorded object artifacts, or repeat selected isolated object commands in WSL.

No corpus, link, archive composition, NRO creation or installation is performed.
Execution requires the retained frozen source fixture and external inputs listed
in final-inputs.json; this is deliberately not a hermetic rebuild recipe.
"""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--group', choices=['all', 'runtime', 'renderer'], default='all')
    parser.add_argument('--unit', action='append', default=[])
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    directory = args.root / 'out/t1958-rebuild'
    plan = json.loads((directory / 'replay-plan.json').read_text(encoding='utf-8-sig'))
    units = [u for u in plan['units'] if (args.group == 'all' or u['group'] == args.group)
             and (not args.unit or u['unit'] in args.unit)]
    if not units:
        parser.error('No units selected')
    if args.execute:
        if os.name != 'posix':
            parser.error('Execute the isolated compiler commands inside WSL')
        for mount in ['/mnt/c', '/mnt/v', '/tmp']:
            if shutil.disk_usage(mount).free < 40 * 1024**3:
                parser.error('Less than 40 GiB free: ' + mount)
        manifest = json.loads((directory / 'final-inputs.json').read_text())
        for item in manifest['inputs']:
            path = Path(item['path'])
            if not path.is_file() or digest(path) != item['sha256_after']:
                parser.error('Frozen input unavailable or changed: ' + str(path))
    results = []
    temporary_root = Path(plan['temporary_root'])
    for unit in units:
        artifact = args.root / unit['artifact']
        if args.execute:
            output = Path(unit['build_output'])
            if output.suffix != '.o' or not output.resolve().is_relative_to(temporary_root.resolve()):
                parser.error('Output is outside the isolated object directory')
            command = unit['command']
            if unit['command_kind'] == 'shell':
                command = ['bash', '-e', '-o', 'pipefail', '-c', command]
            env = dict(os.environ)
            env.update(unit.get('environment', {}))
            log = directory / ('replay-' + unit['group'] + '-' + unit['unit'] + '.log')
            with log.open('w') as stream:
                subprocess.run(command, cwd=unit['cwd'], env=env, stdout=stream,
                               stderr=subprocess.STDOUT, check=True)
            if digest(output) != unit['candidate_sha256']:
                raise RuntimeError('Replayed object differs from its recorded artifact: ' + unit['unit'])
        if not artifact.is_file() or digest(artifact) != unit['candidate_sha256']:
            raise RuntimeError('Artifact differs from its recorded SHA256: ' + str(artifact))
        results.append(unit['comparison_status'])
    print(json.dumps({'artifacts_verified': len(results), 'comparison_counts': dict(collections.Counter(results)),
                      'integration_approved': False, 'nro_created': False}, indent=2))


if __name__ == '__main__':
    main()
