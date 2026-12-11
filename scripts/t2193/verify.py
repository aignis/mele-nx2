"""Audit actual F1/F2 scanner selection; reuse T2093 evidence without rebuilding."""
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = Path(sys.argv[1]).resolve()
ROOT = Path('/mnt/v/masseffect/me1-sw2')
OUT = ROOT / 'out/t2193-scanner-audit'
OUT.mkdir(parents=True, exist_ok=True)
H = 'renderer/base133/layers/01/t8_dirty_scanner.h'
AR = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
GIT = ['git', '--git-dir=' + str(ROOT / '.git')]
read = lambda p: json.loads(Path(p).read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
digest = lambda b: hashlib.sha256(b).hexdigest()
blob = lambda c, p: subprocess.check_output(GIT + ['show', c + ':' + p])

bank_path = REPO / 'metadata/t2093/bank.json'
bank = read(bank_path)
assert bank['status'] == 'PASS_SCANNER_CONTRACTS_AND_CONTROLLED_CPU_WORKLOAD'
consumers = read(REPO / 'metadata/t2093/recipe.json')['consumer_depfiles']
assert len(consumers) == 5
old_hash, new_hash = bank['baseline_header_sha256'], bank['candidate_header_sha256']
assert digest(blob(bank['base_commit'], H)) == old_hash
assert digest(blob(bank['source_commit'], H)) == new_hash

results = {}
for name, folder, artifact, expected in [
    ('F1', 't2033-f1', 'F1-runtime-ME1', old_hash),
    ('F2', 't2181-f2', 'F2-sinBucket-ME1', new_hash),
]:
    directory = ROOT / 'out' / folder
    index = read(directory / 'link-index.json')
    command = read(directory / 'link-command.json')['command']
    archive = Path(next(t for t in command if t.endswith(('/libvideocore.a', '/libvideocore-f2.a'))))
    assert sha(archive) == index['inputs'][str(archive)]
    verification = read(directory / 'verification.json')
    artifacts = {}
    for suffix in ['.nro', '.map', '-nx2.elf']:
        p = directory / (artifact + suffix)
        assert sha(p) == verification['artifacts'][p.name]['sha256']
        artifacts[str(p)] = sha(p)
    link_map = (directory / (artifact + '.map')).read_text()
    linked_queue = 'VideoCore::DirtyScanner::DrainImageWrites()' in link_map
    assert linked_queue == (name == 'F2')
    rows = []
    if name == 'F1':
        recorded = read(ROOT / 'out/t1958-rebuild/final-unit-results.json')
        frozen = Path('/tmp/me1-build/t1958/final-src')
        assert sha(frozen / H) == expected
        assert digest(blob(recorded['source_commit'], H)) == expected
    else:
        package = read(directory / 'receipt.json')
        selected = {x['object']['member']: x['object'] for x in package['replaced']}
    for member in consumers:
        content = subprocess.check_output([AR, 'p', str(archive), member])
        actual = digest(content)
        assert '(' + member + ')' in link_map
        if name == 'F1':
            u = next(x for x in recorded['units'] if x.get('member') == member)
            assert actual == u['candidate_sha256'] == sha(ROOT / u['artifact'])
            assert u['compile_rc'] == 0 and u['approved_for_object_correspondence']
            assert str(frozen / H) in u['compiler_dependency_paths']
            receipt = ROOT / 'out/t1958-rebuild/final-unit-results.json'
            source_commit = u['source_commit']
        else:
            obj = selected[member]
            receipt = Path(obj['receipt'])
            assert sha(receipt) == obj['receipt_sha256']
            r = read(receipt)
            body = {k: v for k, v in r.items() if k != 'receipt_digest_sha256'}
            assert digest(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()) == r['receipt_digest_sha256']
            assert r['compile_returncode'] == 0
            assert actual == obj['sha256'] == r['object']['sha256'] == sha(obj['path'])
            header = next(x for x in r['headers'] if x['git_path'] == H)
            assert header['git_blob_sha256'] == header['sha256_before'] == header['sha256_after'] == expected
            source_commit = header['commit']
            assert digest(blob(source_commit, H)) == expected
            frozen_header = directory / 'source' / H
            assert sha(frozen_header) == expected
        rows.append(dict(member=member, sha256=actual, receipt=str(receipt), receipt_sha256=sha(receipt), source_commit=source_commit, scanner_sha256=expected))
    results[name] = dict(archive=str(archive), archive_sha256=sha(archive), artifacts=artifacts, scanner_sha256=expected,
                         includes_T2093=name == 'F2', linked_DrainImageWrites=linked_queue, objects=rows,
                         link_index_sha256=sha(directory / 'link-index.json'))

logs = ROOT / 'out/t2093-f2-dirty-ranges/bank-final'
log_hashes = {}
for variant, data in bank['results'].items():
    for i, sample in enumerate(data['samples']):
        p = logs / f'{variant}-{i}.log'
        text = p.read_text()
        if variant != 'baseline':
            assert 'REGRESSIONS_PASS' in text
        fields = next(x for x in text.splitlines() if x.startswith('BENCH ')).split()
        assert list(map(int, fields[1:])) == [sample[k] for k in ['pages_visited', 'scan_ns', 'invalidations', 'wall_ns']]
        assert sample['invalidations'] == 600
        log_hashes[str(p)] = sha(p)

result = dict(task='T2193', status='PASS_FROZEN_LINK_SELECTION_AUDIT',
    utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), source_ref='entrega/t2193-dirty-invalidation', base_commit='aa968111',
    delta=dict(integration='2dd744a6fec223a651749d6c289263032170c618', path=H, old_sha256=old_hash, new_sha256=new_hash),
    builds=results, reused_bank=dict(path=str(bank_path), sha256=sha(bank_path), log_hashes=log_hashes,
    scope=bank['scope'], limits=bank['limits'], rerun=False),
    physical=dict(status='PENDING_COMPARABLE_RUNS', scan_ns=None,
        attribution='F1 lacks T2093 and F2 includes it, but F2 changes other renderer components: aggregate F1/F2 scan_ns alone cannot isolate 2.4 causality.'),
    E2_F2a='Use the F1 old scanner hash; only 2.1/2.2 deltas. Do not copy the current integration scanner into rebuilt F2a consumers.',
    limits=['No production changes, builds, new NRO, FTP or timing estimates.',
        'F1 evidence uses recorded T1958 compile results, dependency list, frozen header/blob and exact linked archive member identity; not new generated per-object provenance.',
        'Map and link-index attest selected archive members; no global corpus provenance PASS.'])
(OUT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(status=result['status'], consumers=len(consumers), F1_T2093=False, F2_T2093=True, reused_logs=len(log_hashes), physical=result['physical']), indent=2))
