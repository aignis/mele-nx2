"""Reproduce E2's emitted-block regression and extend guest-memory/state coverage."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

p=argparse.ArgumentParser()
p.add_argument('--stage',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
root=Path(__file__).resolve().parents[1];stage=a.stage.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
env={**os.environ,'GOPROXY':'off','GOTOOLCHAIN':'local'}
commands=[]
def hashes(paths):
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
def run(name,args,cwd=root,allowed=(0,),watch=()):
    before=hashes(watch)
    with (out/(name+'.txt')).open('wb') as f:
        proc=subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=180)
    after=hashes(watch)
    if before!=after:raise RuntimeError(f'{name}: observed input changed during execution')
    commands.append({'name':name,'argv':list(map(str,args)),'cwd':str(cwd),'exit':proc.returncode,
                     'observed_inputs_before':before,'observed_inputs_after':after})
    if proc.returncode not in allowed:raise RuntimeError(f'{name}: exit={proc.returncode}, see {out/(name+".txt")}')
    return proc.returncode

source=stage/'pkg/lifter/arm64_lifter_mmx.go';fixed=source.read_bytes()
old=b'uzp2 v16.4h, v18.4h, v18.4h';new=b'uzp2 v16.8h, v18.8h, v18.8h'
assert fixed.count(new)==2 and old not in fixed
try:
    source.write_bytes(fixed.replace(new,old))
    run('old-emitter',['go','test','./pkg/lifter','-run','^TestWriteEmittedProbe$','-count=1','-v'],stage)
    shutil.copyfile(stage/'probe_emitted.s',out/'old-emitted.s')
finally:
    source.write_bytes(fixed)
run('go-test',['go','test','./pkg/lifter','-count=1'],stage)
run('go-vet',['go','vet','./pkg/lifter','./cmd/me1-cpu-check'],stage)
shutil.copyfile(stage/'probe_emitted.s',out/'emitted.s')
clang=Path('C:/Program Files/LLVM/bin/clang.exe');qemu=Path('C:/Program Files/qemu/qemu-system-aarch64.exe')
run('native-build',[clang,'-O1',root/'tools/difftest/mmx/native.c','-o',out/'native.exe'])
run('native',[out/'native.exe'],watch=(out/'native.exe',root/'tools/difftest/mmx/native.c'))
bare=[]
for kind,assembly in [('fixed',out/'emitted.s'),('old',out/'old-emitted.s')]:
    elf=out/(kind+'-bare.elf')
    run(kind+'-build',[clang,'--target=aarch64-none-elf','-march=armv8.5-a','-mstrict-align',
        '-nostdlib','-ffreestanding','-O1','-fuse-ld=lld','-Wl,-Ttext=0x40080000','-Wl,-e,_start',
        root/'tools/difftest/mmx/emitted_bare.c',assembly,'-o',elf])
    label='bare' if kind=='fixed' else 'old-bare'
    code=run(label,[qemu,'-M','virt','-cpu','max','-m','1024','-nographic',
                    '-semihosting-config','enable=on,target=native','-kernel',elf],allowed=(0,1),
             watch=(elf,assembly,root/'tools/difftest/mmx/emitted_bare.c'))
    bare.append({'variant':kind,'process_exit':code,'verdict':'content checked by compare_emitted.py'})
def wsl(path):
    s=str(path).replace('\\','/');return '/mnt/'+s[0].lower()+s[2:]
run('linux-run',['wsl','-e','bash',wsl(root/'scripts/check_mmx_linux.sh'),wsl(stage),wsl(out)],
    watch=(out/'emitted.s',root/'tools/difftest/mmx/emitted_linux.c',stage/'pkg/runtime/core/recomp_context.h'))
run('compare',['python',root/'tools/difftest/mmx/compare_emitted.py',out])
manifest=json.loads((stage.parent/'lifter-source-manifest.json').read_text())
for rel,digest in {**manifest['files_after'],**manifest['added_files']}.items():
    assert hashlib.sha256((stage/rel).read_bytes()).hexdigest()==digest,rel
files=[out/n for n in ('emitted.s','old-emitted.s','fixed-bare.elf','old-bare.elf','emitted-linux','native.exe','native.txt','bare.txt','old-bare.txt','linux.txt','go-test.txt','go-vet.txt','compare.txt')]
result={'emitter':'actual LiftInstructionToBuf; MMX encodings without 0x66',
        'bare':bare,'positive_blocks':7,'old_negative_blocks':7,'linux_cases':56,
        'unaligned_guest_cases':16,'q16_q17_q18_guards':8,'x86_reference_cases':24,
        'scope':'MMX arithmetic, register/memory/alias, context MMX fields and vector preservation; not x87/MMX aliasing, whole chunk or NRO execution',
        'commands':commands,
        'files':[{'path':str(f),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in files]}
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
print((out/'compare.txt').read_text().strip())
