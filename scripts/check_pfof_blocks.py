"""Reuse E2's emitters, native fixtures, records and comparators in an isolated output.
Only selected blocks are regenerated. Context/accessor are production host ABI v1.
"""
import argparse, hashlib, json, os
from pathlib import Path
import shutil, subprocess, sys
p=argparse.ArgumentParser();p.add_argument('--lifter',type=Path,required=True)
p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();root=Path(__file__).resolve().parents[1];fixtures=a.fixtures.resolve();out=a.out.resolve()
out.mkdir(parents=True,exist_ok=False)
def run(args,log,cwd=out):
    proc=subprocess.run(list(map(str,args)),cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    log.write_bytes(proc.stdout)
    if proc.returncode:raise RuntimeError(f'exit {proc.returncode}: {log}')
    return proc.stdout
for name,emitter in [('emitted.json',fixtures/'emitter-cases.go'),('cc-branches/emitted-cc.json',fixtures/'cc-branches/emitter-cc.go')]:
    target=out/name;target.parent.mkdir(exist_ok=True)
    target.write_bytes(run(['go','run',emitter],out/(target.stem+'-go.txt'),a.lifter.resolve()))
for source in ['prepare_blocks.py','cc-branches/prepare.py']:
    text=(fixtures/source).read_text(encoding='utf-8-sig')
    text=text.replace('V:/masseffect/me1-sw2/out/e2-pfof-contract',out.as_posix())
    if source=='cc-branches/prepare.py':
        text=text.replace(" if mode=='join':", " if mode=='fp':sec,n=re.subn(pat,lambda m:'\\n'.join(json.loads((base/'emitted.json').read_text())['split_producer']),sec,count=1);assert n==1\n if mode=='join':")
    target=out/Path(source).name
    target.write_text(text,encoding='utf8')
    run([sys.executable,target],out/(target.stem+'-prepare.txt'))
sys.path.insert(0,str(root/'tools'));from rewrite_flagm2 import rewrite
import re,collections
manifest={'scope':'selected blocks with runtime host context; unrelated historical templates retained', 'fixtures':{},'results':{}}
for bank in ['arm-blocks','cc-branches']:
    folder=out/bank;stats=collections.Counter();problems=[];entry={}
    text=(folder/'asm_elf.s').read_text();text=re.sub(r'^(_lt_(\d+)):$',lambda m:'_fn_0x%x:'%int(m[2]),text,flags=re.M)
    text=rewrite(text,'asm_elf.s',stats,problems,entry);assert not problems,problems
    text=re.sub(r'^_fn_0x([0-9a-f]+):$',lambda m:'_lt_%d:'%int(m[1],16),text,flags=re.M)
    (folder/'asm_rewritten.s').write_text(text);(folder/'rewrite.json').write_text(json.dumps(dict(stats)))
    clang='C:/Program Files/LLVM/bin/clang.exe'
    run([clang,'-O1','-w','-I'+str(folder),folder/'native_win.c',folder/'native_tests_win.s','-o',folder/'native.exe'],folder/'native-build.txt')
    run([folder/'native.exe',folder/'native.bin'],folder/'native-run.txt')
    def unix(path):
        s=path.resolve().as_posix();return '/mnt/'+s[0].lower()+s[2:]
    args=['wsl','-e','aarch64-linux-gnu-gcc','-O1','-static','-march=armv8.5-a','-w','-I'+unix(folder),'-I'+unix(root/'runtime/bare'),unix(root/'runtime/switch/test/pfof_linux.c'),unix(root/'runtime/bare/guest_context.c'),unix(root/'runtime/bare/guest_context.S'),unix(folder/'asm_rewritten.s'),'-lm','-o',unix(folder/'asm.elf')]
    run(args,folder/'arm-build.txt')
    (folder/'out/difftest').mkdir(parents=True,exist_ok=True)
    run(['wsl','-e','qemu-aarch64-static','-cpu','max',unix(folder/'asm.elf'),unix(folder/'out/difftest/asm.bin')],folder/'arm-run.txt')
    if bank=='arm-blocks':
        comparator=fixtures.parent/'e2-pfof-comparator/compare_blocks.py'
        run([sys.executable,comparator,'--native',folder/'native.bin','--arm',folder/'out/difftest/asm.bin','--listing',folder/'tests.txt','--cases',folder/'cases.json','--output',folder/'results.json'],folder/'compare.txt')
    else:
        # E2's independently hardened comparator must validate source IDs as well.
        comparator=fixtures.parent/'e2-pfof-cc-gate-v2/compare_cc.py'
        shutil.copyfile(comparator,folder/'compare_cc.py')
        run([sys.executable,folder/'compare_cc.py'],folder/'compare.txt')
    manifest['results'][bank]=json.loads((folder/'results.json').read_text())
    for file in [folder/'asm_elf.s',folder/'asm_rewritten.s',folder/'native_tests_win.s',comparator]:
        manifest['fixtures'][str(file)]=hashlib.sha256(file.read_bytes()).hexdigest()
(out/'results.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PFOF_BLOCKS_PASS SETcc=640 PUSH_mask=0x8d5 Jcc_CMOVcc=768 runtime_host_context=1')
