"""Prepare exact final identities offline. No network access in this script."""
import argparse, hashlib, json, re
from pathlib import Path
LABELS = ['r1-corrected', 'r3', 'f4-v1-t2592']
def prepare(config, output):
    spec = json.loads(Path(config).read_text(encoding='utf-8-sig'))
    assert [b['label'] for b in spec['builds']] == LABELS, 'Expected three final candidates in order'
    rows = []
    for b in spec['builds']:
        assert b['runs'] and len(set(b['runs'])) == len(b['runs'])
        assert all(re.fullmatch('[0-9a-f]{32}', r) for r in b['runs']), 'Exact run IDs required'
        nro = Path(b['nro']).resolve()
        with nro.open('rb') as f:
            header = f.read(96)
        assert len(header) == 96 and header[16:20] == b'NRO0', 'Invalid NRO'
        digest = hashlib.file_digest(nro.open('rb'), 'sha256').hexdigest()
        assert digest == b['sha256'], 'Final approved NRO SHA256 mismatch'
        rows.append(dict(b, nro=str(nro), build=header[64:80].hex(), bytes=nro.stat().st_size))
    result = dict(task='T2648', builds=rows, execution_gate='WAIT_FINAL_BUILDS_AND_USER_TESTS_CLOSED',
                  limits=['Preparation is offline; --finished only after user confirms all selected runs closed.',
                          'No legacy/all-pending selection: each run must be explicitly approved.'])
    Path(output).write_text(json.dumps(result, indent=2)+'\n')
    return result
if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('config');p.add_argument('output');a=p.parse_args()
    prepare(a.config,a.output);print('PREPARED_NO_FTP')
