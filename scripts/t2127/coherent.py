"""T2136: rebuild selected replay consumers under one overlay header contract.

Stops on the first compiler/link/runtime blocker and preserves exact commands.
Only writes task-owned /tmp and out directories; never changes E2's build.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2136-coherent-replay'
B = Path('/tmp/me1-build/t2136')
S = B/'source'
U = Path('/home/icasula/e3-t5-f952-20261123')
B.mkdir(parents=True, exist_ok=True)
S.mkdir(exist_ok=True)
with tarfile.open(O/'source.tar') as archive:
    archive.extractall(S, filter='data')
blobs = {}
for line in (O/'blobs.txt').read_text(encoding='utf-8-sig').splitlines():
    fields, name = line.split('\t',1)
    blobs[name] = fields.split()[2]
def identity(p):
    data = p.read_bytes()
    result = dict(path=str(p), sha256=hashlib.sha256(data).hexdigest())
    if p.is_relative_to(S):
        name = p.relative_to(S).as_posix()
        result['git_blob'] = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if result['git_blob'] != blobs[name]:
            normalized = data.replace(b'\r\n',b'\n')
            normalized_blob = hashlib.sha1(b'blob '+str(len(normalized)).encode()+b'\0'+normalized).hexdigest()
            assert normalized_blob == blobs[name], name
            p.write_bytes(normalized)
            return identity(p)
        assert result['git_blob'] == blobs[name], name
    else:
        result['provenance'] = 'inherited dependency bytes, not source-to-object accredited'
    return result
snapshot = [identity(p) for p in S.rglob('*') if p.is_file()]
(O/'source-identity.json').write_text(json.dumps(snapshot,indent=2))
prior = json.loads((R/'out/t2106-linux/result.json').read_text())
template = next(x['command'] for x in prior['commands'] if x['name']=='liverpool-compile')
prefix = template[:template.index('-c')]
prefix = [x.replace('/tmp/me1-build/t2099/source',str(S)) for x in prefix]
closure = json.loads((R/'out/t2127-replay-abi/result.json').read_text())['rebuild_inherited_selected']
# Check the consumer that exposes the ABI mismatch first, then all other dependents.
closure.sort(key=lambda x: (not x['object'].endswith('/vk_rasterizer.cpp.o'),x['object']))
result = dict(task='T2136', base=(O/'base.txt').read_text().strip(), status='BUILDING',
    closure_objects=len(closure), commands=[], phases={x:'NOT_REACHED' for x in ['init','register','submit','present','readback','drain']})
def save():
    (O/'result.json').write_text(json.dumps(result,indent=2))
for index,row in enumerate(closure):
    relative = row['object'].split('CMakeFiles/shadps4.dir/src/',1)[1][:-2]
    candidates = [S/'renderer/base133/layers/01'/Path(relative).name,
                  S/'renderer/base133/base'/relative, U/'upstream/src'/relative]
    source = next(p for p in candidates if p.exists())
    obj = B/(str(index)+'.o')
    dep = B/(str(index)+'.d')
    cc = prefix+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
    # Include the layer that supplies DirtyScanner, matching the backend contract.
    before = identity(source)
    p = subprocess.run(cc,cwd=U/'build',capture_output=True,text=True)
    (O/(str(index)+'-compile.log')).write_text(p.stdout+p.stderr)
    after = identity(source)
    assert before == after, 'source changed while compiling'
    entry = dict(object=row['object'], command=cc, rc=p.returncode, source=before)
    if dep.exists():
        paths = dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
        entry['dependencies']=[identity(Path(n)) for n in paths if Path(n).is_file()]
    if p.returncode:
        result.update(status='BLOCKED_COMPILE', first_blocker=row['object'], error=p.stderr[-12000:])
    else:
        entry['output']=identity(obj)
    result['commands'].append(entry)
    save()
    print(row['object'],p.returncode,flush=True)
    if p.returncode:
        break
else:
    result['status']='REBUILD_COMPLETE_LINK_PENDING'
    save()
