"""Read-only build-input preflight; never compile, configure, archive or link."""
import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--repo', type=Path, default=Path('/mnt/v/masseffect/me1-sw2'))
ap.add_argument('--closure', default='a76ee05994f3725ef1f326a550e71e34b88339c1')
a = ap.parse_args()
root = a.repo
out = root/'out/t3653'
out.mkdir(parents=True, exist_ok=True)

def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def read(path):
    return json.loads(Path(path).read_text())

def git(*args):
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()

def config(name):
    return json.loads(git('show', a.closure+':build/noncorpus/'+name+'.json'))

cfg, corpus, link, providers = [config(n) for n in ('config', 'corpus', 'link', 'providers')]
reference = read(root/'out/t3613/RESTORED/delivery.json')
assert sha(reference['nro']) == reference['sha256'] == cfg['reference_nro_sha256'] == link['reference_sha256'] == corpus['reference_sha256']
assert not providers['pending'] and not link['unresolved_provider_boundaries']
assert len(corpus['objects']) == 466
for path, digest in corpus['objects'].items():
    assert sha(path) == digest, path
for name, row in providers['providers'].items():
    assert sha(row['path']) == row['sha256'], name
manifest = read(root/'out/t3650/configured-inputs.json')
assert len(manifest['units']) == len(cfg['sources']) == 270
assert {u['source'] for u in manifest['units']} == {u['source'] for u in cfg['sources']}
checked = []
reconfigure_required = []
for unit in manifest['units']:
    receipt = read(unit['receipt'])
    body = {k:v for k,v in receipt.items() if k != 'receipt_digest_sha256'}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()).hexdigest()
    assert digest == receipt['receipt_digest_sha256'], unit['name']
    assert receipt['compile_returncode'] == 0, unit['name']
    if receipt['command'] != unit['command']:
        reconfigure_required.append(unit['name'])
    assert sha(unit['object']) == receipt['object']['sha256'], unit['name']
    checked.append(dict(name=unit['name'], object_sha256=receipt['object']['sha256'], receipt_sha256=sha(unit['receipt'])))
assert len({u['name'] for u in manifest['units']}) == 270
assert len([t for t in link['tokens'] if 'unit' in t]) == 83
assert len([u for u in manifest['units'] if u['source'].startswith(('renderer/', 'third_party/noncorpus/'))]) == 187
assert read(root/'out/t3650/closure.json')['status'] == 'PASS_RENDERER_CLOSURE_ONLY'
integration = git('rev-parse', 'integration/me1')
integrated = subprocess.run(['git', '-C', str(root), 'merge-base', '--is-ancestor', a.closure, integration]).returncode == 0
free = {p:shutil.disk_usage(p).free for p in ('/mnt/c', '/mnt/v')}
assert min(free.values()) >= 40*1024**3, free
result = dict(task='T3653', status='PASS_PREFLIGHT_ONLY', closure_commit=a.closure,
              integration_commit=integration, closure_integrated=integrated,
              reference_nro=reference['nro'], reference_sha256=reference['sha256'],
              frozen_corpus=466, source_units=270, runtime_roles=83, videocore_roles=187,
              objects_and_receipts=checked, command_mismatches_requiring_build=reconfigure_required,
              provider_hashes={k:v['sha256'] for k,v in providers['providers'].items()},
              free_bytes=free, compiled=False, linked=False, FTP=False,
              next_gate='Confirm integration before configure/build and clean link',
              limitations=['Checks existing object/receipt consistency; integration dependency equivalence remains required',
                           'No complete control, binary comparison, check_nro, ISA or graphics claim'])
(out/'preflight.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k != 'objects_and_receipts'}))
