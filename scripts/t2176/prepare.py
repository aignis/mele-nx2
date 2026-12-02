"""Pin the accepted ISA reference, without building or running the game."""
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path('/mnt/v/masseffect/me1-sw2')
BASE = ROOT / 'out/t2033-f1'
OUT = ROOT / 'out/t2176-f2-isa'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text())


def main():
    OUT.mkdir(exist_ok=True)
    reference = BASE / 'isa-t2041.json'
    audit = read(reference)
    assert audit['status'] == 'PASS_ISA_ONLY'
    checks = []

    def check(path, expected):
        actual = sha(path) if path.is_file() else None
        checks.append(dict(path=str(path), expected=expected, actual=actual,
                           status='MATCH' if actual == expected else 'MISSING' if actual is None else 'MISMATCH'))

    for name, expected in audit['artifacts'].items():
        check(BASE / name, expected)
    for name, key in [('verification.json', 'verification_sha256'),
                      ('receipt.json', 'candidate_receipt_sha256'),
                      ('link-index.json', 'candidate_link_index_sha256')]:
        check(BASE / name, audit[key])
    evidence = BASE / 'isa-evidence-t2041'
    for name, expected in audit['proof_sha256'].items():
        check(evidence / name, expected)
    delta = read(evidence / 'input-delta.json')
    inputs = []
    for item in delta['inputs']:
        check(Path(item['path']), item['sha256'])
        inputs.append(dict(path=item['path'], sha256=item['sha256'], kind=item['kind'],
                           members=item.get('members', [])))
    gaps = [item for item in checks if item['status'] != 'MATCH']
    result = dict(task='T2176', status='REFERENCE_READY' if not gaps else 'REFERENCE_GAPS',
                  utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  reference=dict(path=str(reference), sha256=sha(reference), verdict=audit['status'],
                                 artifacts=audit['artifacts'], scope=audit['scope']),
                  ordered_LOAD_count=delta['ordered_LOAD_count'], inputs=inputs,
                  checks=checks, gaps=gaps,
                  candidate_status='WAITING_FOR_E2_LINK_AND_CHECK_NRO_PASS',
                  next_steps=['Verify candidate artifacts against E2 verification and link receipt.',
                              'Compare every ordered map LOAD input and every changed archive member to this inventory; additions/removals explicit.',
                              'Audit changed executable objects and their final linked sections or discarded sections; inherit only exact hash matches.',
                              'Scan final resolved ELF, raw executable words, guards and ELF/NRO binding using T2041 policy.'],
                  limits=['Preparation only; no candidate ISA verdict.',
                          'Hash inheritance proves byte identity, not source-to-object provenance or correctness.',
                          'T2041 uses selected architecture policy masks, not exhaustive extension/control-flow proof.',
                          'No compilation, functional bank, Linux graphics bank, QEMU, Thor or FTP invoked.'])
    (OUT / 'reference.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status=result['status'], reference_sha256=sha(reference),
                          checks=len(checks), inputs=len(inputs), gaps=gaps), indent=2))


if __name__ == '__main__':
    main()
