"""Read-only applicability gate: F2 changes versus retained Thor CPU links. No runs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

p=argparse.ArgumentParser()
p.add_argument('--root',required=True)
p.add_argument('--nm',required=True)
p.add_argument('--out',required=True)
a=p.parse_args();root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()
def local(p): return Path(str(p).replace('/mnt/v/','V:/'))
def read(p): return json.loads(p.read_text())
changed=subprocess.check_output(['git','diff-tree','--no-commit-id','--name-only','-r','c1a0a871'],text=True).splitlines()
changed=[p for p in changed if p.startswith(('renderer/','runtime/'))]
package=root/'out/t2068-f2/package.json'
if not package.exists(): package=Path('metadata/t2068/package.json')
f2=read(package)
members=[r['member'] for r in f2['replacements']]
dirty_manifest=root/'out/t2093-f2-dirty-ranges/objects.json'
dirty=read(dirty_manifest)
assert {r['member'] for r in dirty['objects']} <= set(members)
changed_headers=[p for p in changed if p.endswith('.h')]
rows=[]
for rel in ['out/t2048-thor-f1','out/t2087-light-bridge/thor']:
    folder=root/rel;manifest=folder/'manifest.json';j=read(manifest)
    binary=local(j['binary']['path']);assert sha(binary)==j['binary']['sha256']
    inputs=[x for x in j['link_command'] if x.endswith(('.o','.a'))]
    mapped=(folder/'link.map').read_text(errors='replace')
    loads=[x[5:].strip() for x in mapped.splitlines() if x.startswith('LOAD ')]
    conflicts=[m for m in members if any(Path(x).name==m or ('('+m+')') in x for x in inputs+loads)]
    assert not conflicts,conflicts
    symbols=subprocess.check_output([a.nm,'--defined-only',str(binary)],text=True)
    unexpected=[line for line in symbols.splitlines() if re.search(r'\b(?:lift_vc_\w*|_ZN\w*Vulkan\w*|_ZN\w*Liverpool\w*)$',line)]
    assert not unexpected,unexpected[:10]
    assert re.search(r'\bme1_gnm_dispatch$',symbols,re.M)
    assert re.search(r'\blift_pm4_execute_packet$',symbols,re.M)
    providers=[]
    for obj in [x for x in inputs if Path(x).name in ['sw_gnm_driver.o','lift_pm4_queue.o','lift_videoout.o']]:
        objpath=local(obj)
        undefined=subprocess.check_output([a.nm,'--undefined-only',str(objpath)],text=True)
        assert not re.search(r'\blift_vc_',undefined)
        candidates=[objpath.with_suffix('.receipt.json'),objpath.parent.parent/(objpath.stem+'-receipt.json')]
        receipt=next((x for x in candidates if x.exists()),None)
        assert receipt is not None, obj
        r=read(receipt);deps=r.get('sources',[])+r.get('headers',[])
        paths=[d.get('git_path',d.get('path','')) for d in deps]
        collisions=[h for h in changed if any(x.endswith(h) for x in paths)]
        assert not collisions,collisions
        assert not any('LIFT_VIDEOCORE' in x for x in r.get('command',[]))
        providers.append(dict(object=obj,sha256=sha(objpath),receipt=str(receipt),receipt_sha256=sha(receipt),
            dependencies=paths,changed_dependency_intersection=collisions,undefined_symbols=undefined.splitlines(),LIFT_VIDEOCORE_defined=False))
    rows.append(dict(manifest=rel+'/manifest.json',manifest_sha256=sha(manifest),
        binary=j['binary'],map_sha256=sha(folder/'link.map'),inputs=inputs,load_count=len(loads),
        f2_object_intersection=conflicts,renderer_defined_symbol_matches=unexpected,providers=providers))
result=dict(task='T2116',status='PASS_F2_EXCLUDED_FROM_CURRENT_THOR_CPU_LINKS',
    changed_source_commit='c1a0a871a078c18e1fcfc58b33bd6fffba9040f4',changed_sources=changed,
    f2_package=str(package),f2_package_sha256=sha(package),f2_replacement_members=members,links=rows,
    t2093_manifest_sha256=sha(dirty_manifest),t2093_members_already_covered=[r['member'] for r in dirty['objects']],
    route='me1_gnm_dispatch -> lift_pm4_batch_prepare/commit_next -> lift_pm4_execute_packet (CPU PM4 process in sw_gnm_driver.o); no lift_vc_* renderer provider.',
    THOR_2='no aplica al renderer; no CPU non-regression battery launched because changed F2 objects and dependencies are excluded',
    recipe=None,limitations='Not a renderer correctness/performance claim; does not exclude future impact if a Thor CPU link changes. Exclusion checked for F1 de05426a and latest optional1.6 a61e3b33; neither binary changed.')
(out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],links=len(rows),changed_sources=len(changed),f2_replacements=len(members),load_counts=[r['load_count'] for r in rows],battery_launched=False),indent=2))
