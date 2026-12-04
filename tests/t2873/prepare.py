from pathlib import Path
import subprocess, tarfile, io, hashlib, json, shutil
W=Path(__file__).resolve().parents[2]
R=Path('V:/masseffect/me1-sw2')
O=R/'out/t2873'; O.mkdir(exist_ok=True)
PIN='3aaddf5876ceebf51df19b8449948d7ec2847fca'
module=O/'module';module.mkdir(exist_ok=True)
raw=subprocess.check_output(['git','archive',PIN,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(module,filter='data')
M=module/'tests/t2548/historical'
(M/'cmd/corpus').mkdir(exist_ok=True)
shutil.copyfile(W/'tests/t2873/corpus.go',M/'cmd/corpus/main.go')
shutil.copyfile(W/'tests/t2873/corpus_test.go',M/'cmd/corpus/main_test.go')
assert not (O/'generated').exists(), 'Preserve prior attempt before generation'
cmd=['C:/Program Files/Go/bin/go.exe']
for args in [['test','-mod=vendor','./pkg/lifter','./pkg/emitter','./cmd/corpus'],['vet','-mod=vendor','./cmd/corpus'],['build','-mod=vendor','-trimpath','-o',str(O/'corpus.exe'),'./cmd/corpus']]:
 p=subprocess.run(cmd+args,cwd=M,capture_output=True,text=True);(O/(args[0]+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
image=R/'out/wt-yield/out/lift/guest_image.bin'
assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
sources=R/'out/t2354-f41/sources'
p=subprocess.run([str(O/'corpus.exe'),str(image),str(sources),str(O/'generated')],capture_output=True,text=True)
(O/'generation.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
for name in ['machine.h','bank.cpp','clock.h']:shutil.copyfile(W/'tests/t2873'/name,O/'generated'/name)
shutil.copyfile(M/'pkg/runtime/core/recomp_context.h',O/'generated/recomp_context.h')
(O/'identity.json').write_text(json.dumps(dict(base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip(),historical_commit=PIN,image_sha256=sha(image),corpus={p.name:sha(p) for p in sorted(sources.glob('code_*.s'))},sources={p.name:sha(p) for p in (W/'tests/t2873').glob('*') if p.is_file()}),indent=2))
print(p.stdout)
