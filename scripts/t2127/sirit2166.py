"""T2166: rebuild Sirit and its bank consumers against one Module definition."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

R=Path('/mnt/v/masseffect/me1-sw2'); O=R/'out/t2166-coherent-sirit'
B=Path('/tmp/me1-build/t2166'); U=Path('/home/icasula/e3-t5-f952-20261123')
O.mkdir(exist_ok=True); B.mkdir(parents=True,exist_ok=True)
assert not (O/'result.json').exists(), 'Do not repeat build or execution'
def ident(p):
    p=Path(p); return dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def check(d):
    assert ident(d['path'])['sha256']==d['sha256'], d['path']
base=json.loads((R/'out/t2160-coherent-replay/result.json').read_text())
bank=json.loads((R/'out/t2144-linux-command/result.json').read_text())
rows=[x for x in bank['commands'] if any('sirit' in d['path'].lower() for d in x['dependencies'])]
assert len(rows)==19
for d in base['link_inputs']: check(d)
T=B/'unified'; shutil.copytree('/tmp/me1-build/t2144/unified',T)
S=B/'sirit'; shutil.copytree(U/'upstream/externals/sirit',S,ignore=shutil.ignore_patterns('.git'))
# Keep the bank's existing ordered-container definition, with one physical header.
shutil.copyfile(T/'src/sirit/sirit.h',S/'include/sirit/sirit.h')
(T/'src/sirit/sirit.h').unlink()
# All includes now resolve to this copy; no second definition in unified/src.
header=ident(S/'include/sirit/sirit.h')
old_header=next(x for x in json.loads((R/'out/t2144-linux-command/source-identity.json').read_text()) if x['path'].endswith('/sirit/sirit.h'))
assert header['sha256']==old_header['sha256']
result=dict(task='T2166',baseline='140ae639',status='BUILDING',commands=[],
            module_definition=header,module_definition_origin=old_header,
            bank_source_commit=bank['base'],sirit_commit=subprocess.check_output(['git','-C',str(U/'upstream/externals/sirit'),'rev-parse','HEAD'],text=True).strip(),
            inherited_inputs=base['link_inputs'],attribution='Frozen T2160 bank; only Sirit and 19 Module consumers rebuilt; no production edits.')
def save(): (O/'result.json').write_text(json.dumps(result,indent=2))
def remap(s):
    return s.replace('/tmp/me1-build/t2144/unified',str(T)).replace(str(U/'upstream/externals/sirit'),str(S))
def compile_one(name,cc,source):
    key=hashlib.sha256(name.encode()).hexdigest()[:20]; obj=B/(key+'.o'); dep=B/(key+'.d')
    cc=cc+['-MD','-MF',str(dep),'-c',str(source),'-o',str(obj)]
    before=ident(source); start=time.monotonic()
    p=subprocess.run(cc,cwd=U/'build',capture_output=True,text=True)
    (O/(key+'.log')).write_text(p.stdout+p.stderr)
    entry=dict(name=name,command=cc,rc=p.returncode,source=before,seconds=time.monotonic()-start)
    if dep.exists():
        paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
        entry['dependencies']=[ident(x) for x in paths if Path(x).is_file()]
    assert ident(source)==before
    result['commands'].append(entry)
    if p.returncode:
        result['status']='PARKED_COMPILE'; save(); raise SystemExit(name+' failed')
    entry['output']=ident(obj)
    save(); print(name,'PASS',flush=True)
    return str(obj)
template=rows[0]['command']; prefix=[remap(x) for x in template[:template.index('-MD')]]
# Match language, optimization, ISA, NDEBUG and libc++ for library and consumers.
library_prefix=['/usr/bin/clang++-19','-I'+str(S/'include'),'-I'+str(S/'src'),'-isystem',str(S/'externals/SPIRV-Headers/include'),'-stdlib=libc++','-fexperimental-library','-O2','-DNDEBUG','-std=gnu++23','-fPIE','-march=x86-64-v3']
units=[x for x in json.loads((U/'build/compile_commands.json').read_text()) if '/sirit/src/' in x['file']]
assert len(units)==19
objects=[]
for row in units:
    source=Path(remap(row['file']))
    rel=source.relative_to(S).as_posix()
    blob=subprocess.check_output(['git','-C',str(U/'upstream/externals/sirit'),'show',result['sirit_commit']+':'+rel])
    assert hashlib.sha256(blob).hexdigest()==ident(source)['sha256']
    objects.append(compile_one(rel,library_prefix,source))
archive=B/'libsirit.a'; subprocess.run(['ar','rcs',str(archive),*objects],check=True)
replacements={}
for row in rows:
    for d in row['dependencies']: check(d)
    cc=[remap(x) for x in row['command'][:row['command'].index('-MD')]]
    replacements[row['output']['path']]=compile_one(row['object'],cc,Path(remap(row['source']['path'])))
for row in result['commands']:
    for d in row['dependencies']: check(d)
    check(row['output'])
command=[replacements.get(x,x) for x in base['link']['command']]
command=[str(archive) if x=='externals/sirit/src/libsirit.a' else x.replace('out/t2160-coherent-replay/replay.map','out/t2166-coherent-sirit/replay.map') for x in command]
command[command.index('-o')+1]=str(O/'replay')
p=subprocess.run(command,cwd=U/'build',capture_output=True,text=True)
(O/'link.log').write_text(p.stdout+p.stderr); result['link']=dict(command=command,rc=p.returncode)
for d in base['link_inputs']: check(d)
if p.returncode:
    result['status']='PARKED_LINK'; save(); raise SystemExit('link failed')
result['binary']=ident(O/'replay'); result['archive']=ident(archive)
shutil.copyfile(archive,O/'libsirit.a')
env=dict(os.environ,**base['environment'])
run=['timeout','300','xvfb-run','-a',str(O/'replay'),base['capture']['path'],'0x55c20000']
check(base['capture']); result.update(status='RUNNING',execution_attempts=1,environment=base['environment']); save()
start=time.monotonic()
with (O/'replay.log').open('w') as log: p=subprocess.run(run,cwd=O,env=env,stdout=log,stderr=subprocess.STDOUT)
log=(O/'replay.log').read_text(errors='replace')
result['run']=dict(command=run,rc=p.returncode,seconds=time.monotonic()-start)
result['phases']={k:('PASS' if 'T8B_BINK_ABI '+v+' result=0' in log else 'NOT_REACHED_OR_FAILED') for k,v in [('init','init'),('register','register_buffers'),('submit','submit_gfx'),('present','present')]}
result['phases']['readback']='PASS' if list(O.glob('*.png')) and 'GPU_FORMATTED=1' in log else 'NOT_REACHED_OR_FAILED'
idx=log.rfind('T8B_BINK_ABI present result=0')
result['phases']['drain']='PASS' if idx>=0 and 'T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE' in log[idx:] else 'NOT_REACHED_OR_FAILED'
result['status']='COMPLETED' if p.returncode==0 else 'PARKED_RUNTIME'
result['log']=ident(O/'replay.log'); save()
for name in ['result.json','replay.log']:
    with gzip.open(O/(name+'.gz'),'wb') as f: f.write((O/name).read_bytes())
print(result['status'],result['phases'],flush=True)
