"""Audit built candidate selection and receipts; never link or compose an NRO."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2874'))
from pipeline import load, sha
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t1987'))
from compile_with_receipt import compute_receipt_digest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2879'))
from guard import inspect, semantic, digest

def audit(base, plan, mapfile, elf, nm):
    requirement=plan['fallback_audit']
    policy=load(requirement['baseline_policy'])
    assert sha(requirement['baseline_policy'])==requirement['baseline_policy_sha256']
    assert policy['inventory_digest']==digest(json.dumps(base,sort_keys=True).encode())
    old={r['path']:r['sha256'] for r in base['selected'] if r['kind'] in ('corpus','bridge')}
    assert {r['container']:r['sha256'] for r in policy['entries']}==old, 'Incomplete baseline policy'
    jobs=plan['jobs']; replacements={j['replaces']:j['object'] for j in jobs}
    expected={replacements.get(r['path'],r['path']) for r in base['selected']}
    loads={line[5:].strip() for line in Path(mapfile).read_text().splitlines() if line.startswith('LOAD ')}
    selected={p for p in loads if p.endswith(('.o','.a'))}
    assert selected==expected, ('Unexpected/missing link inputs',selected^expected)
    assert not (set(replacements)&loads), 'Old corpus/bridge selected'
    for j in jobs:
        q=load(j['receipt'])
        assert q['receipt_digest_sha256']==compute_receipt_digest(q)
        assert q['compile_returncode']==0 and q['command']==j['command']
        assert q['object']['path']==j['object'] and q['object']['sha256']==sha(j['object'])
        assert q['transformations'], 'Missing generation provenance'
        assert q['depfile'] and q['sources']
        assert any(s['local_path']==j['source'] for s in q['sources'])
        for s in q['sources']+q['headers']:
            assert s['sha256_before']==s['sha256_after']==sha(s['local_path'])
            if s['origin']=='git': assert s['git_blob_sha256']==s['sha256_before']
        for t in q['transformations']:
            assert t['returncode']==0
            for entry in [t['script']]+t['inputs']:
                assert entry['sha256_before']==entry['sha256_after']==sha(entry['local_path'])
                if entry['origin']=='git': assert entry['git_blob_sha256']==entry['sha256_before']
            for entry in t['outputs']:
                assert entry['sha256_after']==sha(entry['local_path'])
    for r in base['selected']:
        if r['path'] not in replacements: assert sha(r['path'])==r['sha256']
    native_inputs=inspect(policy, sorted(expected), plan['forbidden_symbols'])
    # Inspect the final ELF too: catches code/symbols introduced by implicit libraries.
    final_native=inspect(policy, [elf], plan['forbidden_symbols'])
    report=load(requirement['semantic_report'])
    assert sha(requirement['semantic_report'])==requirement['semantic_report_sha256']
    assert sha(requirement['runtime_witness'])==report['runtime_witness_sha256']
    assert sha(requirement['generation_receipt'])==requirement['generation_receipt_sha256']
    semantic(report, requirement['emitted_files'],requirement['expected_operations'],requirement['expected_targets'])
    symbols=subprocess.check_output([nm,'--defined-only',elf],text=True)
    names=[l.split()[-1] for l in symbols.splitlines() if l.split()]
    for name in plan['required_guest_symbols']: assert names.count(name)==1, name
    assert not set(names)&set(plan['forbidden_symbols']), 'Old bridge/fallback symbol defined'
    effective_members=[]
    maptext=Path(mapfile).read_text()
    for r in native_inputs:
        if r['member'] is not None:
            token=r['container']+'('+r['member']+')'
            effective_members.append(dict(container=r['container'],member=r['member'],ordinal=r['ordinal'],sha256=r['sha256'],mentioned_in_map=token in maptext))
    return dict(status='CPP_STATIC_AUDIT_PASS_SEMANTIC_ACCEPTANCE_PENDING',
                archive_members=effective_members,
                semantic_report_sha256=sha(requirement['semantic_report']),
                fresh_objects=len(jobs),selected_inputs=len(expected),elf_sha256=sha(elf),map_sha256=sha(mapfile),
                limits=['No whole-game correctness or performance claim; semantic fallback needs source review and runtime witnesses; report consistency alone is insufficient','Inherited runtime/archives retained by hash only'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['inventory','plan','map','elf','nm','out']: p.add_argument('--'+key,required=True)
    a=p.parse_args(); result=audit(load(a.inventory),load(a.plan),a.map,a.elf,a.nm)
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
