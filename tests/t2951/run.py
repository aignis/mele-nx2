"""VDIVSS directed bank against native x86; old emitter negative."""
from pathlib import Path
import sys,subprocess,hashlib,json,tarfile,io,struct,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]) if len(sys.argv)>1 else Path('V:/masseffect/me1-sw2/out/t2951');O.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def export(rel,dst):
 b=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert b==(W/rel).read_bytes().replace(b'\r\n',b'\n'),rel;dst.write_bytes(b);blobs[rel]=hashlib.sha256(b).hexdigest()

export('tests/t2951/run.py',O/'recipe.py')
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2951';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
for src,name in [('tests/t2951/fixture.go','fixture.go'),('tests/t2951/emit_test.go','emit_test.go'),('tests/t2873/corpus_test.go','corpus_test.go')]:export(src,C/name)
commands=[]
def run(label,args,cwd=W,expected=0):
 r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=240);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr);commands.append(dict(label=label,args=args,returncode=r.returncode));assert r.returncode==expected,(label,r.stderr.decode(errors='replace')[-2000:]);return r.stdout
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
run('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2951'],M)
gen=['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2951',str(image)]
run('generate',gen+[str(O/'candidate.cpp'),str(O/'reference.cpp')],M)
# Generate the unmodified prior emitter independently from its committed blob.
old_commit='115174abf4b83f64c2ea4d55a522522474b12e6e'
old=subprocess.check_output(['git','show',old_commit+':tests/t2873/corpus.go'],cwd=W)
(C/'main.go').write_bytes(old.replace(b'func main(){',b'func corpusMain(){',1))
run('generate-old',gen+[str(O/'old.cpp'),str(O/'old-reference.cpp')],M)
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources');old_headers=json.loads(subprocess.check_output(['git','show','501ada9c:metadata/tasks/T2910/receipt.json'],cwd=W))['t2903_artifacts_preserved']
for name in ['recomp_context.h','flags.h']:
 assert sha(prior/name)==old_headers['sources'+chr(92)+name];(O/name).write_bytes((prior/name).read_bytes())
for src,name in [('tests/t2873/machine.h','machine.h'),('tests/t2873/clock.h','clock.h'),('tests/t2951/bank.cpp','bank.cpp')]:export(src,O/name)
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ['.h','.cpp']};linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+linux(O)]
run('build-x86',['wsl','-d','Ubuntu','--','g++','-std=c++17','-O2','-mavx','-DGENERATE_ORACLE','-I'+linux(O),linux(O/'reference.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'oracle.elf')])
run('x86',['wsl','-d','Ubuntu','--',linux(O/'oracle.elf'),linux(image),linux(O/'oracle.bin')])
run('build',cc+[linux(O/'candidate.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'paired.elf')])
q=['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf'),linux(image),linux(O/'oracle.bin')]
a=run('qemu',q);b=run('qemu-repeat',q);assert a==b and b'PASS two frequencies' in a
run('build-old',cc+[linux(O/'old.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'old.elf')])
q[q.index(linux(O/'paired.elf'))]=linux(O/'old.elf');run('old-negative',q,expected=2)
assert b'FIRST_DISAGREEMENT hz=16777219 pc=2c142 xmm0=3f800000 expected=426e6b24' in (O/'old-negative.stderr').read_bytes()
assert all(sha(O/n)==h for n,h in compiled.items())
r=dict(task='T2951',commit=commit,result='PASS_VDIVSS_TWO_FREQUENCIES_X86_QEMU_REPEAT_OLD_NEGATIVE',source_blobs=blobs,compiled=compiled,commands=commands,old_emitter=dict(commit=old_commit,blob_sha256=hashlib.sha256(old).hexdigest()),historical_commit=pin,rounding='FE_TONEAREST; native MXCSR=0x1f80; ARM64 FPCR=0',reuse='SwARc 9170ecc1 alias source temporary precedent, MIT Copyright 2026 JT; existing PS4Recomp/D lifter retained for other operations.',scope='Only VDIVSS XMM register/memory operands corrected; T2949 shared XMM operations and 816 separate YMM sites are not certified or changed.',coverage='Every PC 0x2c11f..0x2c18e for both frequencies, native x86 instruction bytes for conversion/divides; native stores rebased to fixture memory; all 16 XMM and YMMH registers, ten DWORD stores, two QWORD frequencies; flags and guest MXCSR preserved.',limits=['No general MXCSR rounding/exceptions emulation, NaN or denormal validation, F4 equivalence, full startup or performance claim.','Synthetic upper lanes deliberately nonzero at entry, unlike VMOVSS loads before this directed segment.'],free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');
if len(sys.argv)==1:
 meta=W/'metadata/tasks/T2951';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(r['result'])
