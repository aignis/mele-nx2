"""T2160: link accredited auxiliaries with existing providers; one Xvfb run."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import time

R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2160-coherent-replay'
B=Path('/tmp/me1-build/t2160');B.mkdir(parents=True,exist_ok=True)
U=Path('/home/icasula/e3-t5-f952-20261123/build')
with tarfile.open(O/'recipe-input.tar') as t:t.extractall(B,filter='data')
M=B/'metadata/tasks/T2158'
recipe=json.loads((M/'link-recipe.json').read_text())
aux=json.loads((M/'receipt.json').read_text())
provider=json.loads((R/'out/t2156-diagnostic-providers/result.json').read_text())
bank=json.loads((R/'out/t2144-linux-command/result.json').read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ident(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def check(row):assert sha(row['path'])==row['sha256'],row['path']
assert aux['status']=='NINE_AUXILIARIES_COMPILED' and len(aux['commands'])==9
assert aux['batch_inputs_stable']
for row in aux['commands']:
    assert row['compile_returncode']==0 and row['dependency_returncode']==0
    for k in ('output','source_original','source_frozen','preserved_source'):check(row[k])
    for d in row['dependencies']:check(d)
for row in bank['commands']:
    assert row['rc']==0
    check(row['output'])
providers=[]
for row in provider['commands']:
    if row['name'] in ('terminal','stage','sinks'):
        check(row['object']);check(row['source'])
        for d in row['dependencies']:check(d)
        providers.append(row['object']['path'])
assert len(providers)==3
command=recipe['command'].copy()
command[command.index('-o')+1]=str(B/'replay')
command=[x.replace('out/t2158-native-aux/replay.map','out/t2160-coherent-replay/replay.map') for x in command]
command+=providers+['-Wl,--wrap=main','-pthread']
inputs=[]
for s in command:
    if s.endswith(('.o','.a')):
        p=Path(s) if Path(s).is_absolute() else U/s
        inputs.append(ident(p))
result=dict(task='T2160',auxiliary_commit='729a4a71',bank_base=aux['bank_base'],
    providers_source_commit=provider['provider_source_commit'],provider_delivery='9b07be40',
    attribution='Frozen T2144 bank plus T2158 rebuilt historical auxiliary fixtures and T2156 providers. Later F2 changes absent; no attribution to current integration HEAD.',
    source_receipts={str(p):sha(p) for p in (M/'receipt.json',R/'out/t2144-linux-command/result.json',R/'out/t2156-diagnostic-providers/result.json')},
    link_inputs=inputs,auxiliary_objects=[x['output'] for x in aux['commands']],provider_objects=providers,
    status='LINKING',phases={k:'NOT_REACHED' for k in ('init','register','submit','present','readback','drain')})
def save():(O/'result.json').write_text(json.dumps(result,indent=2))
save()
p=subprocess.run(command,cwd=U,capture_output=True,text=True)
(O/'link.log').write_text(p.stdout+p.stderr)
result['link']=dict(command=command,rc=p.returncode)
for item in inputs:check(item)
if p.returncode:
    result['status']='PARKED_LINK';save();raise SystemExit(0)
shutil.copy2(B/'replay',O/'replay');result['binary']=ident(O/'replay');save()
# Match the existing Linux XDG/SDL recipe and create its parent before any ELF
# static initializer can call create_directory(shadPS4).
xdg=B/'xdg';xdg.mkdir(exist_ok=True)
env=dict(os.environ,XDG_DATA_HOME=str(xdg),SDL_VIDEODRIVER='x11',SDL_AUDIODRIVER='dummy',SDL_AUDIO_DRIVER='dummy',LP_NUM_THREADS='1')
capture=R/'out/jobdump/run-20261122-movie/flip_001.me1cap'
result['capture']=ident(capture)
result['environment']={k:env[k] for k in ('XDG_DATA_HOME','SDL_VIDEODRIVER','SDL_AUDIODRIVER','SDL_AUDIO_DRIVER','LP_NUM_THREADS')}
run=['timeout','300','xvfb-run','-a',str(B/'replay'),str(capture),'0x55c20000']
result.update(status='RUNNING',execution_attempts=1);save()
start=time.monotonic()
with (O/'replay.log').open('w') as log:
    p=subprocess.run(run,cwd=O,env=env,stdout=log,stderr=subprocess.STDOUT)
text=(O/'replay.log').read_text(errors='replace')
result['run']=dict(command=run,rc=p.returncode,seconds=time.monotonic()-start)
for phase,label in [('init','init'),('register','register_buffers'),('submit','submit_gfx'),('present','present')]:
    if 'T8B_BINK_ABI '+label+' result=0' in text:result['phases'][phase]='PASS'
pngs=list(O.glob('*.png'))
result['phases']['readback']='PASS' if pngs and 'GPU_FORMATTED=1' in text else 'NOT_REACHED_OR_FAILED'
present=text.rfind('T8B_BINK_ABI present result=0')
result['phases']['drain']='PASS' if present>=0 and 'T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE' in text[present:] else 'NOT_REACHED_OR_FAILED'
result['status']='RUN_COMPLETED' if p.returncode==0 else 'PARKED_RUNTIME'
result['artifacts']=[ident(x) for x in O.iterdir() if x.suffix in ('.png','.rgba','.log')]
result['sink_logs']=[ident(x) for x in (R/'out/t2156-diagnostic-providers/runs').rglob('*.log')]
save()
with gzip.open(O/'result.json.gz','wb') as z:z.write((O/'result.json').read_bytes())
print(dict(status=result['status'],rc=p.returncode,phases=result['phases']),flush=True)
