"""Audit built candidate selection and receipts; never link or compose an NRO."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from pipeline import load, sha
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t1987'))
from compile_with_receipt import compute_receipt_digest

def audit(base, plan, mapfile, elf, nm):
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
    symbols=subprocess.check_output([nm,'--defined-only',elf],text=True)
    names=[l.split()[-1] for l in symbols.splitlines() if l.split()]
    for name in plan['required_guest_symbols']: assert names.count(name)==1, name
    assert not set(names)&set(plan['forbidden_symbols']), 'Old bridge/fallback symbol defined'
    return dict(status='CPP_SELECTION_AUDITED_INHERITED_PROVENANCE_PARTIAL',
                fresh_objects=len(jobs),selected_inputs=len(expected),elf_sha256=sha(elf),map_sha256=sha(mapfile),
                limits=['No whole-game correctness or performance claim','Inherited runtime/archives retained by hash only'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['inventory','plan','map','elf','nm','out']: p.add_argument('--'+key,required=True)
    a=p.parse_args(); result=audit(load(a.inventory),load(a.plan),a.map,a.elf,a.nm)
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
