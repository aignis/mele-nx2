"""Prove corpus membership by historical source/compile ledgers and exact bytes."""
import hashlib
import json
from pathlib import Path, PurePosixPath

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t3622/r1'
O.mkdir(parents=True, exist_ok=True)
def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()
def load(path): return json.loads(Path(path).read_text())
pins = {
    'out/t2390-ring-objects/candidate-corpus.json': '796fcc619600cd68227e74c6132c2852d10802f7254ca5e9d23c9a7a87750523',
    'out/t2407-worker-order/replacement-recipe.json': '52a99b7d749b587f6752273b01c09e4e2e4414fb42b1c1dc69e41574c242b301',
    'out/t2416-io-counter-acquire/replacement-recipe.json': '0aa880e98c07c49d63307df4540c75e818140212eb3f40e5ae622e5af7a3a0a2',
    'out/t2423-audio-order/replacement-recipe.json': 'f4d01b7f09ee90cb29ea8e13a2713966233c07946e8ad1c5707c80d9fc7bc16d',
}
for path, digest in pins.items(): assert sha(R/path) == digest, path
base = load(R/next(iter(pins)))['rows']
assert len(base) == 466
by = {row['name']: row for row in base}
assert len(by) == 466
for path in list(pins)[1:]:
    for row in load(R/path)['rows']:
        assert row['name'] in by and row['replaces']['name'] == row['name']
        by[row['name']] = row
corpus = load(Path(__file__).with_name('corpus.json'))['objects']
old = load(R/'out/t3621/corpus-verification.json')['objects']
assert len(corpus) == 466 and len(old) == 402 and set(old) <= set(corpus)
selected = load(R/'out/t3613/RESTORED/link-selection.json')['selected']['switch']
assert sha(R/'out/t3613/RESTORED/T3613-CONTROL-ME1.nro') == 'a09f313e345e1e598c5c2ae451289911429b781ac7b84325baed760053ca1c00'
assert all(selected[path] == digest for path, digest in corpus.items())
assert {PurePosixPath(path).name for path in corpus} == set(by)
evidence = []
for path, digest in corpus.items():
    row = by[PurePosixPath(path).name]
    # Membership requires ledger identity plus source and object bytes, never a filename pattern.
    assert row['object_sha256'] == digest == sha(path)
    assert sha(row['source']) == row['source_sha256']
    if path in old: continue
    receipt = Path(row['compile_receipt'])
    assert sha(receipt) == row['compile_receipt_sha256']
    rec = load(receipt)
    assert rec['compile_returncode'] == 0 and rec['object']['sha256'] == digest
    assert any(s['sha256_before'] == s['sha256_after'] == row['source_sha256'] for s in rec['sources'])
    assert any(s['origin'] == 'generated' for s in rec['sources'])
    proof = dict(path=path, sha256=digest, corpus_member=row['name'], source=row['source'], source_sha256=row['source_sha256'], compile_receipt=str(receipt), compile_receipt_sha256=sha(receipt), membership='Historical 466-member corpus ledger, exact generated assembly and compiler output, selected by control')
    evidence.append(proof)
assert len(evidence) == 64
result = dict(status='PASS_FROZEN_CORPUS_MEMBERSHIP', manifest_pins=pins, selected_control_sha256='a09f313e345e1e598c5c2ae451289911429b781ac7b84325baed760053ca1c00', corpus_members=466, historical_partial_census=402, additional_proven_members=evidence, regenerated=False, limitations='Membership and byte preservation proof; does not repeat historical transform correctness, compiler provenance or ISA audits.')
result['corpus_manifest_sha256'] = sha(Path(__file__).with_name('corpus.json'))
result['control_selection_sha256'] = sha(R/'out/t3613/RESTORED/link-selection.json')
(O/'corpus-membership.json').write_text(json.dumps(result, indent=2)+'\n')
print('PASS: 466 historical corpus members; all 64 additions proven by source, receipt, object and control selection')
