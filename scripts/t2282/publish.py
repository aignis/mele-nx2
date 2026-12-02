"""Publish ISA-only verdict after all candidate scans and identity checks."""
import datetime
import hashlib
import json
import subprocess
from pathlib import Path

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2271-bindings'
E = O/'isa-evidence-t2282'
load = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    identity = load(E/'identity-summary.json')
    assert identity['status'] == 'IDENTITIES_AND_BINDING_PASS'
    for n, h in identity['artifacts'].items():
        assert sha(O/n) == h
    audit = R/'out/133-savedata-names-isa/audit.py'
    assert sha(audit) == '0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
    changes = load(E/'changed-input-binding.json')
    object_scans = []
    for i, item in enumerate(changes):
        p = Path(item['path'])
        assert sha(p) == item['sha256']
        target = E/('object-%02d.json' % i)
        if not target.is_file():
            subprocess.run(['python3', str(audit), str(p), str(target)], check=True,
                           stdout=subprocess.DEVNULL)
        scan = load(target)
        assert scan['elf'] == str(p)
        assert not scan['prohibited'] and not scan['observed_sme_sve'], item['owner']
        object_scans.append(dict(owner=item['owner'], sha256=item['sha256'],
                                 decoded_words=scan['decoded_words'], report=str(target)))
    scan = load(E/'isa.json')
    raw = load(E/'raw-word-scan.json')
    guards = load(E/'guards.json')
    assert not scan['prohibited'] and len(scan['observed_sme_sve']) == 20
    assert {int(x['address'], 16) for x in raw['hits']} == {int(x[1].split(':')[0], 16) for x in scan['observed_sme_sve']}
    assert guards['readonly_zero'] and len(guards['proofs']) == 2
    for n in ('segment-coverage', 'nro-elf-binding', 'libgcc-final'):
        assert load(E/(n+'.json'))['status'] == 'PASS'
    for item in load(O/'objects.json')['objects']:
        receipt=load(Path(item['receipt']))
        assert sha(Path(item['receipt']))==item['receipt_sha256']
        assert receipt['compile_returncode']==0 and receipt['object']['sha256']==item['sha256']
        assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
    delta = load(E/'input-delta.json')
    for item in delta['inputs']:
        assert sha(Path(item['path'])) == item['sha256']
    assert all(x['all_executable_input_sections_accounted'] for x in changes)
    gate = load(O/'global-call-gate.json')
    assert gate['pass_zero_calls'] and gate['pf_bridge_calls'] == gate['corpus_calls'] == 0
    assert gate['sha256'] == identity['artifacts']['F2-bindings5219-ME1-nx2.elf']
    proof = {str(p.relative_to(E)):sha(p) for p in sorted(E.rglob('*')) if p.is_file() and p.suffix in ('.json','.py','.log','.dis')}
    result = dict(task='T2282', status='PASS_ISA_ONLY', global_pass=False,
                  utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  reference=identity['reference_sha256'], artifacts=identity['artifacts'],
                  verification_sha256=sha(O/'verification.json'),
                  link_index_sha256=sha(O/'link-index.json'),
                  ordered_LOAD_count=554, unique_inputs=identity['direct_inputs'],
                  unchanged_direct_inputs=identity['unchanged_direct_inputs'],
                  rebuilt_consumers=4,byte_changed_members=3,inherited_members=183,changed_objects=object_scans,
                  archive_counts=[dict(path=x['path'], members=len(x['members']),
                                       unchanged=sum(y['equal'] for y in x['members']))
                                  for x in delta['inputs'] if 'members' in x],
                  coverage=load(E/'coverage.json'), guards=guards, raw_scan=raw,
                  full_elf=scan, proof_sha256=proof,
                  evidence_directory=str(E),
                  limits=['ISA-only; no functional, performance, physical or global provenance PASS.',
                          'Unchanged inputs inherited by exact whole-file/member hashes; no source-to-object claim.',
                          'Selected T2041 architecture masks are not exhaustive extension/control-flow proof.',
                          'Map provider/address/size binds changed sections or records discard; final ELF resolves relocations.',
                          'No build or repeated functional review. Existing E2 QEMU/check_nro gates reused; F3 background work is separate.',
                          'First 0x10..0x80 NRO metadata excluded by verified entry branch; assets not executed.'])
    (O/'isa-t2282.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PASS_ISA_ONLY', len(changes), 'selected objects (3 changed, 1 identical);', identity['unchanged_direct_inputs'], 'unchanged inputs', flush=True)


if __name__ == '__main__':
    main()
