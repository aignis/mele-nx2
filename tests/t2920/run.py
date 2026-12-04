"""Generate overlapping PCs independently and compare QEMU against x86 stack oracle."""
from pathlib import Path
import subprocess,hashlib,tarfile,io,json,sys,time,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2920');O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
def export(rel,dst):
 raw=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert raw== (W/rel).read_bytes().replace(b'\r\n',b'\n'),rel
 dst.write_bytes(raw);blobs[rel]=hashlib.sha256(raw).hexdigest()
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2920';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
for src,dst in [('tests/t2920/fixture.go','fixture.go'),('tests/t2910/emit_test.go','emit_test.go'),('tests/t2873/corpus_test.go','corpus_test.go')]:export(src,C/dst)
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
commands=[]
def cmd(label,args,cwd=W,timeout=240):
 start=time.monotonic();r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=timeout);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr)
 commands.append(dict(label=label,command=args,returncode=r.returncode,seconds=time.monotonic()-start));assert r.returncode==0,(label,r.stderr.decode(errors='replace')[-2500:]);return r.stdout
cmd('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2920'],M)
cmd('generate',['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2920',str(image),str(O/'clock.cpp')],M)
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources')
for n in ['machine.h','recomp_context.h','flags.h']:(O/n).write_bytes((prior/n).read_bytes())
for n in ['bank.cpp','bridge.S','clock.h']:export('tests/t2920/'+n,O/n)
assert (W/'tests/t2873/clock.h').read_bytes()==(W/'tests/t2920/clock.h').read_bytes()
export('tests/t2920/SWARC-LICENSE',O/'SWARC-LICENSE')
(O/'machine.h').write_text('#include "clock.h"\n'+(O/'machine.h').read_text(encoding='utf-8-sig'))
for n in ['guest_context.h','guest_context.S','guest_context_abi.h']:export('runtime/bare/'+n,O/n)
import re
src=Path('V:/masseffect/me1-sw2/out/t2354-f41/sources/code_006.s');assembly=src.read_text();start=assembly.index('_fn_0x67850:');end=assembly.index('\n.globl ',start);body=assembly[start:end]
for pc,t,nextpc in [(0x67860,0xfffffff0,0x67862),(0x6789d,0x100000020,0x6789f)]:
 start=body.index('    mrs x16, cntpct_el0');end=body.index('    mov w19, w16',start)
 inject=''.join(f'    mov{("z" if i==0 else "k")} x16, #{(t>>(16*i))&65535}, lsl #{16*i}\n' for i in range(4))
 body=body[:start]+inject+body[end:]
 marker=f'    // 0x{nextpc:x}:';idx=body.index(marker)
 body=body[:idx]+f'    mov x16, #{nextpc&65535}\n    movk x16, #{nextpc>>16}, lsl #16\n    bl capture\n'+body[idx:]
# Independent RDTSC-only entries use the same split copied from F4, no SHL.
bridge=(O/'bridge.S').read_text();prefix=bridge[:bridge.index('.global capture')]
extra=''
for j,t in enumerate([0xfffffff0,0x100000020]):
 extra+=prefix.replace('reference_run','reference_single'+str(j)).replace('_fn_0x67850','_read'+str(j))
 extra+=f'.global _read{j}\n_read{j}:\n'
 extra+=''.join(f'    mov{("z" if k==0 else "k")} x16, #{(t>>(16*k))&65535}, lsl #{16*k}\n' for k in range(4))
 extra+='    mov w19,w16\n    lsr x16,x16,#32\n    mov w22,w16\n'
 nextpc=[0x67862,0x6789f][j];extra+=f'    mov x16, #{nextpc&65535}\n    movk x16, #{nextpc>>16}, lsl #16\n    ret\n'
(O/'bridge.S').write_text(bridge+extra)
assert body.count('dmb ish')==2
(O/'reference.S').write_text('.arch armv8.4-a\n.text\n.global _fn_0x67850\n'+body)
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ('.h','.cpp','.S')}
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-static','-march=armv8.4-a','-DT2920_INJECT','-I'+linux(O)]
cmd('build-arm64',cc+[linux(O/n) for n in ['bank.cpp','clock.cpp','reference.S','bridge.S','guest_context.S']]+['-o',linux(O/'paired.elf')])
# Compile the production counter provider separately: injection is bank-only.
cmd('build-production-clock',[x for x in cc if x!='-DT2920_INJECT']+['-c',linux(O/'clock.cpp'),'-o',linux(O/'production-clock.o')])
a=cmd('qemu',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);b=cmd('qemu-repeat',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);assert a==b
assert all(sha(O/n)==h for n,h in compiled.items())
preserved={}
for task,ref,key in [('t2903','501ada9c:metadata/tasks/T2910/receipt.json','t2903_artifacts_preserved'),('t2915','4f43876f:metadata/tasks/T2915/receipt.json','sources')]:
 old=json.loads(subprocess.check_output(['git','show',ref],cwd=W))
 base=Path('V:/masseffect/me1-sw2/out')/task/('final' if task=='t2903' else 'sources')
 for n,h in old[key].items():assert sha(base/n)==h;preserved[str(base/n)]=h
receipt=dict(task='T2920',code_commit=commit,source_blobs=blobs,compiled=compiled,commands=commands,upstream=dict(project='JTM-rootstorm/SwARc',commit='9170ecc1ebea55ef48a0a7b9c10882711dd3c213',path='tools/lifter_x86/emit.cpp',url='https://github.com/JTM-rootstorm/SwARc/blob/9170ecc1ebea55ef48a0a7b9c10882711dd3c213/tools/lifter_x86/emit.cpp',license='MIT; Copyright (c) 2026 JT',license_sha256=sha(O/'SWARC-LICENSE'),reuse='EDX:EAX split; provider adapted to F4 2.13GHz instead of upstream 3GHz'),free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},reference_source_sha256=sha(src),reference_transform='extract 0x67850; replace only two counter scaling sequences with identical already-scaled stamps; capture after each read; MFENCE retained',preserved=preserved,result='RDTSC_PASS_FULL_CHAIN_CF_DIVERGENCE_RECORDED',limits=['RDTSC flags all64 combinations isolated F4/CPP; full F4 comparison 16 incoming NZCV combinations PF=1 AF=0 due to historical SHL missing PF update.','At second RDTSC compare all defined flags; OF/AF after SHL32 are undefined. No frequency/latency measurement, NRO or full corpus claim.'],artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');meta=W/'metadata/tasks/T2920';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['result'])
