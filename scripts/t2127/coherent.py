"""T2144: expose existing Linux command wrapper and rebuild coherent consumers.

Stops on the first compiler/link/runtime blocker and preserves exact commands.
Only writes task-owned /tmp and out directories; never changes E2's build.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import shutil

R = Path('/mnt/v/masseffect/me1-sw2')
O = R/'out/t2144-linux-command'
B = Path('/tmp/me1-build/t2144')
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
# Real copies, not symlinks: quoted includes and -I must resolve the same inode.
tree = B/'unified/src'
shutil.copytree(U/'upstream/src',tree,dirs_exist_ok=True)
shutil.copytree(S/'renderer/base133/base',tree,dirs_exist_ok=True)
forwarders = ('core/memory.h','core/debug_state.h','core/emulator_settings.h')
for name in forwarders:
    wrapper = (S/'renderer/base133/base'/name).read_text()
    assert '#ifdef __SWITCH__' in wrapper and '#else\n#include_next "'+name+'"\n#endif' in wrapper
    # Linux branch is an unchanged forwarding wrapper, not an overlay definition.
    shutil.copyfile(U/'upstream/src'/name,tree/name)
# Preserve the existing Linux mapping shim, but give it the same canonical path
# as quoted sibling includes. Its old include directory must no longer be active.
shutil.copyfile(Path('/tmp/me1-build/t2106/include/core/memory.h'),tree/'core/memory.h')
for p in (S/'renderer/base133/layers/01').rglob('*.h'):
    relative=p.relative_to(S/'renderer/base133/layers/01')
    # Original search order is base first, layer01 second, upstream last.
    if not (S/'renderer/base133/base'/relative).exists():
        (tree/relative).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,tree/relative)
# The imported scheduler provider lives in layer10. Fill only missing support
# headers; existing canonical base/layer01 definitions retain precedence.
for p in (S/'renderer/base133/layers/10').rglob('*.h'):
    relative=p.relative_to(S/'renderer/base133/layers/10')
    if not (tree/relative).exists():
        (tree/relative).parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,tree/relative)
shim=B/'linux_commands.h'
shim.write_text('#pragma once\n#include "video_core/renderer_vulkan/vk_common.h"\n#include "commands116.h"\nstatic_assert(sizeof(Blackbox116::Command)==sizeof(vk::CommandBuffer));\n')
prior = json.loads((R/'out/t2106-linux/result.json').read_text())
template = next(x['command'] for x in prior['commands'] if x['name']=='liverpool-compile')
prefix = template[:template.index('-c')]
prefix = [x.replace('/tmp/me1-build/t2099/source',str(S)) for x in prefix]
prefix = [x.replace(str(S/'renderer/base133/base'),str(tree)).replace(str(S/'renderer/base133/layers/01'),str(tree)).replace(str(U/'upstream/src'),str(tree)) for x in prefix]
prefix = [x for x in prefix if x!='-I/tmp/me1-build/t2106/include']
prefix = [('-I'+str(B/'unified')) if x=='-I'+str(U/'upstream') else x for x in prefix]
prefix.insert(1,'-I'+str(S/'renderer/switch_videocore/diagnostics'))
closure = json.loads((R/'out/t2127-replay-abi/result.json').read_text())['rebuild_inherited_selected']
# Check the consumer that exposes the ABI mismatch first, then all other dependents.
def priority(row):
    n=row['object']
    return (0 if n.endswith('/core/debug_state.cpp.o') else 1 if '/video_core/' in n else 2 if '/shader_recompiler/' in n else 3,n)
closure.sort(key=priority)
previous = json.loads((R/'out/t2136-coherent-replay/result.json').read_text())
reused = {x['object']:x for x in previous['commands'] if x['rc']==0}
previous2140=json.loads((R/'out/t2140-unified-replay/result.json').read_text())
reused.update({x['object']:x for x in previous2140['commands'] if x['rc']==0})
if (O/'result.json').exists():
    raw=(O/'result.json').read_bytes()
    (O/('checkpoint-'+hashlib.sha256(raw).hexdigest()[:16]+'.json')).write_bytes(raw)
    checkpoint=json.loads(raw)
    reused.update({x['object']:x for x in checkpoint['commands'] if x['rc']==0})
result = dict(task='T2144', base=(O/'base.txt').read_text().strip(), status='BUILDING',shim=identity(shim),
    closure_objects=len(closure), commands=[], phases={x:'NOT_REACHED' for x in ['init','register','submit','present','readback','drain']})
def save():
    (O/'result.json').write_text(json.dumps(result,indent=2))
def current_dependency_matches(header):
    p=Path(header['path'])
    if not p.exists() or identity(p)['sha256']!=header['sha256']:
        return False
    name=None
    for marker in ('/unified/src/','/source/renderer/base133/base/','/source/renderer/base133/layers/01/','/upstream/src/'):
        if marker in str(p):
            name=str(p).split(marker,1)[1]
            break
    if p.suffix=='.h' and name and (tree/name).exists():
        return identity(tree/name)['sha256']==header['sha256']
    return True
for index,row in enumerate(closure):
    relative = row['object'].split('CMakeFiles/shadps4.dir/src/',1)[1][:-2]
    candidates = [S/'renderer/base133/layers/01'/Path(relative).name,
                  S/'renderer/base133/base'/relative, U/'upstream/src'/relative]
    if relative in ('video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_master_semaphore.cpp'):
        candidates.insert(0,S/'renderer/base133/layers/10'/Path(relative).name)
    selected_source = next(p for p in candidates if p.exists())
    source = tree/relative
    source.parent.mkdir(parents=True,exist_ok=True)
    if source != selected_source:
        shutil.copyfile(selected_source,source)
    key=hashlib.sha256(row['object'].encode()).hexdigest()[:20]
    obj = B/(key+'.o')
    dep = B/(key+'.d')
    cc = prefix+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
    if b'Blackbox116::Command(' in source.read_bytes():
        cc[1:1]=['-include',str(shim)]
    # Include the layer that supplies DirtyScanner, matching the backend contract.
    before = identity(source)
    if row['object'] in reused:
        old = reused[row['object']]
        valid = before['sha256']==old['source']['sha256'] and all(current_dependency_matches(h) for h in old.get('dependencies',[])) and identity(Path(old['output']['path']))['sha256']==old['output']['sha256']
        if valid:
            result['commands'].append(dict(old,reused_from='Prior checkpoint; source, dependencies and object hashes verified'))
            if len(result['commands'])%32==0:
                save()
            continue
    p = subprocess.run(cc,cwd=U/'build',capture_output=True,text=True)
    (O/(key+'-compile.log')).write_text(p.stdout+p.stderr)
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
    prior_link = json.loads((R/'out/t2115-linux/replay.json').read_text())[1]['command']
    replacements = {x['object']:x['output']['path'] for x in result['commands']}
    link = [replacements.get(x,x) for x in prior_link]
    link[link.index('-o')+1]=str(B/'replay')
    link = [x.replace('out/t2115-linux/replay.map','out/t2144-linux-command/replay.map') for x in link]
    p = subprocess.run(link,cwd=U/'build',capture_output=True,text=True)
    (O/'link.log').write_text(p.stdout+p.stderr)
    result['link']=dict(command=link,rc=p.returncode)
    result['status']='BLOCKED_LINK' if p.returncode else 'LINKED'
    save()
    if p.returncode==0:
        shutil.copyfile(B/'replay',O/'replay')
        result['binary']=identity(O/'replay')
        command = ['timeout','240','xvfb-run','-a',str(B/'replay'),str(R/'out/jobdump/run-20261122-movie/flip_001.me1cap'),'0x55c20000']
        import os
        env=dict(os.environ,SDL_VIDEODRIVER='x11',SDL_AUDIODRIVER='dummy',SDL_AUDIO_DRIVER='dummy',XDG_DATA_HOME=str(B/'xdg'),LP_NUM_THREADS='1')
        p=subprocess.run(command,cwd=O,env=env,capture_output=True,text=True)
        log=p.stdout+p.stderr
        (O/'replay.log').write_text(log)
        result['replay']=dict(command=command,rc=p.returncode)
        for phase,label in [('init','init'),('register','register_buffers'),('submit','submit_gfx'),('present','present')]:
            result['phases'][phase]='PASS' if 'T8B_BINK_ABI '+label+' result=0' in log else 'NOT_REACHED_OR_FAILED'
        result['status']='REPLAY_EXITED' if p.returncode==0 else 'BLOCKED_REPLAY'
        save()
