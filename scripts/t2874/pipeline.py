"""T2874: freeze effective base, then reject incomplete C++ replacement plans.
No generation, compilation, linking or NRO conversion is performed here.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shlex
import sys
import subprocess

BRIDGE = {'runtime_lift.o', 'guest_context.o', 'guest_context_asm.o',
          'lift_dispatch_support.o', 'lift_dispatch.o', 'sw_trampoline.o',
          't1977-bare_dispatch_guest.o', 'switch-dispatch_gen.o'}

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(4*1024*1024), b''): h.update(b)
    return h.hexdigest()

def local(p):
    return Path(p.replace('/mnt/v/', 'V:/')) if sys.platform == 'win32' else Path(p)

def asset_sha(p):
    if sys.platform == 'win32' and p.startswith('/home/'):
        return subprocess.check_output(['wsl','-d','Ubuntu','--','sha256sum',p], text=True).split()[0]
    return sha(local(p))

def load(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p, v): Path(p).write_text(json.dumps(v, indent=2)+'\n', encoding='utf-8')
def corpus(n): return bool(re.fullmatch(r'code_\d{3}\.o', n)) or n == 'guest_modules_synth.o'

def freeze(root, out):
    root = Path(root)
    ident = root/'out/t2643/identity.json'
    q = load(ident)
    selected = q['selected']['switch']
    rows = []
    for path, digest in selected.items():
        assert asset_sha(path) == digest, path
        name = PurePosixPath(path).name
        kind = 'corpus' if corpus(name) else 'bridge' if name in BRIDGE else 'runtime' if name.endswith('.o') else 'archive'
        rows.append(dict(path=path, sha256=digest, name=name, kind=kind,
                         provenance='inherited hash only; not source-to-object accredited'))
    names = [x['name'] for x in rows if x['kind']=='corpus']
    assert set(names) == {f'code_{i:03}.o' for i in range(465)} | {'guest_modules_synth.o'}
    assert len(names)==466
    assert BRIDGE <= {x['name'] for x in rows}
    inputs = load(root/'out/t2213-f3-corpus/input-manifest.json')
    for x in inputs['inputs']+[inputs['image']]: assert sha(local(x['path']))==x['sha256']
    result = dict(task='T2874', base='F4-V1+T2592', identity_sha256=sha(ident),
                  identity_path=str(ident), integration_commit='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',
                  command=q['commands']['switch'], selected=rows,
                  input_manifest_sha256=sha(root/'out/t2213-f3-corpus/input-manifest.json'),
                  inputs=inputs, old_generation=load(root/'out/t2354-f41/generation.json'),
                  counts={k:sum(x['kind']==k for x in rows) for k in ['corpus','bridge','runtime','archive']},
                  status='INVENTORY_ONLY_NO_CPP_CANDIDATE')
    save(out, result)
    return result

def validate(base, plan):
    """Fail closed before build: every old guest/bridge object must be replaced.
    Plans are compiler jobs, never mappings to already built objects.
    """
    assert plan['base_identity_sha256']==base['identity_sha256']
    assert len(plan['generator_commit'])==40
    assert len(plan['generator_sha256'])==64
    assert plan['generation_command'] and plan['input_manifest_sha256']==base['input_manifest_sha256']
    fresh = PurePosixPath(plan['object_root'])
    assert fresh.is_absolute() and str(fresh).startswith('/tmp/me1-build/'), 'WSL task-local objects required'
    assert not local(str(fresh)).exists(), 'Refuse reuse of an existing object root'
    must={x['path'] for x in base['selected'] if x['kind'] in ('corpus','bridge')}
    jobs=plan['jobs']
    assert {x['replaces'] for x in jobs} >= must, 'Old corpus/bridge fallback'
    assert len({x['replaces'] for x in jobs})==len(jobs), 'Duplicate replacement'
    assert {x['replaces'] for x in jobs} <= {x['path'] for x in base['selected']}
    outputs=[]
    for job in jobs:
        obj=PurePosixPath(job['object'])
        assert obj.is_relative_to(fresh) and '..' not in obj.parts
        assert Path(job['source']).suffix in ('.cpp','.cc','.cxx'), 'Every replacement must compile C++'
        assert job['transform_spec'] and job['depfile'] and job['receipt']
        assert job['command'][0].endswith('g++') and '-c' in job['command']
        assert '-o' in job['command'] and job['command'][job['command'].index('-o')+1]==str(obj)
        assert job['source'] in job['command'] and '-MMD' in job['command']
        assert not any(t.startswith('@') or t.endswith(('.o','.a')) and t!=str(obj) for t in job['command']), 'Hidden/old compile inputs'
        outputs.append(str(obj))
    assert len(set(outputs))==len(outputs)
    assert plan['forbidden_symbols'], 'Explicit old-bridge symbol denylist required'
    assert plan['required_guest_symbols'], 'Exact guest entrypoint coverage required'
    return dict(status='PLAN_VALIDATED_NOT_BUILT', replacements=len(jobs), inherited=len(base['selected'])-len(jobs))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode', required=True)
    f=sub.add_parser('inventory'); f.add_argument('--repo',required=True); f.add_argument('--out',required=True)
    v=sub.add_parser('validate'); v.add_argument('--inventory',required=True); v.add_argument('--plan',required=True)
    a=p.parse_args()
    if a.mode=='inventory': print(json.dumps(freeze(a.repo,a.out)['counts']))
    else: print(json.dumps(validate(load(a.inventory),load(a.plan))))
if __name__=='__main__': main()
