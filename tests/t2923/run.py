"""Generate overlapping PCs independently and compare QEMU against x86 stack oracle."""
from pathlib import Path
import subprocess,hashlib,tarfile,io,json,sys,time,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2923');O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
def export(rel,dst):
 raw=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert raw== (W/rel).read_bytes().replace(b'\r\n',b'\n'),rel
 dst.write_bytes(raw);blobs[rel]=hashlib.sha256(raw).hexdigest()
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2923';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
for src,dst in [('tests/t2923/fixture.go','fixture.go'),('tests/t2923/emit_test.go','emit_test.go'),('tests/t2873/corpus_test.go','corpus_test.go')]:export(src,C/dst)
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
commands=[]
def cmd(label,args,cwd=W,timeout=240):
 start=time.monotonic();r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=timeout);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr)
 commands.append(dict(label=label,command=args,returncode=r.returncode,seconds=time.monotonic()-start));assert r.returncode==0,(label,r.stderr.decode(errors='replace')[-2500:]);return r.stdout
cmd('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2923'],M)
cmd('generate',['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2923',str(image),str(O/'insert.cpp')],M)
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources')
for n in ['machine.h','recomp_context.h','flags.h']:(O/n).write_bytes((prior/n).read_bytes())
for n in ['bank.cpp','bridge.S']:export('tests/t2923/'+n,O/n)
for n in ['guest_context.h','guest_context.S','guest_context_abi.h']:export('runtime/bare/'+n,O/n)
parts=['.arch armv8.4-a\n.text\n'];reference={}
for j,(name,pc) in enumerate([('code_236.s',0xe03efa),('code_241.s',0xe50c01),('code_241.s',0xe50d42)]):
 src=Path('V:/masseffect/me1-sw2/out/t2354-f41/sources')/name;s=src.read_text();i=s.index(f'    // 0x{pc:x}: INSERTQ');i=s.index('\n',i)+1;end=s.index('    // ',i);body=s[i:end]
 assert body.count('\n')==4 and 'bfi x17, x16, #8, #8' in body
 parts.append(f'.global _site{j}\n_site{j}:\n'+body+f'    mov x16, #{(pc+6)&65535}\n    movk x16, #{(pc+6)>>16}, lsl #16\n    ret\n')
 reference[hex(pc)]=dict(source=name,source_sha256=sha(src),body_sha256=hashlib.sha256(body.encode()).hexdigest())
(O/'reference.S').write_text(''.join(parts));compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ('.h','.cpp','.S')}
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-static','-march=armv8.4-a','-I'+linux(O)]
cmd('build-arm64',cc+[linux(O/n) for n in ['bank.cpp','insert.cpp','reference.S','bridge.S','guest_context.S']]+['-o',linux(O/'paired.elf')])
a=cmd('qemu',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);b=cmd('qemu-repeat',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);assert a==b
assert all(sha(O/n)==h for n,h in compiled.items())
receipt=dict(task='T2923',code_commit=commit,source_blobs=blobs,compiled=compiled,commands=commands,reference=reference,reference_transform='extract four ARM64 instructions per site unchanged; add isolated entry and next-PC return',amd_manual='AMD APM vol4 26568 rev3.22 pp154-155; https://kib.kiev.ua/x86docs/AMD/AMD64/26568_APM_v4-r3.22.pdf',policy='Preserve undefined XMM[127:64], matching F4; legacy YMM upper preserved; no flags/MXCSR/GPR/memory changes.',reuse='F4 bfi mask/insert semantics with original source captured first; GPL-2.0-or-later inherited D lifter; T2878 SIMD alias/preservation precedent. SwARc 9170ecc1 rejects INSERTQ; no unsupported upstream emission claimed.',result='PASS_THREE_SITES_EXPECTED_F4_CPP_QEMU_REPEAT',recipe='python tests/t2923/run.py',free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');meta=W/'metadata/tasks/T2923';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['result'])
