"""Shared XMM alias capture against native x86; T2951 negative."""
from pathlib import Path
import sys,subprocess,hashlib,json,tarfile,io,struct,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2956');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def export(rel,dst):
 b=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert b==(W/rel).read_bytes().replace(b'\r\n',b'\n'),rel;dst.write_bytes(b);blobs[rel]=hashlib.sha256(b).hexdigest()

export('tests/t2956/run.py',O/'recipe.py')
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2956';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
for src,name in [('tests/t2956/fixture.go','fixture.go'),('tests/t2956/emit_test.go','emit_test.go'),('tests/t2873/corpus_test.go','corpus_test.go')]:export(src,C/name)
commands=[]
def run(label,args,cwd=W,expected=0):
 r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=240);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr);commands.append(dict(label=label,args=args,returncode=r.returncode));assert r.returncode==expected,(label,r.stderr.decode(errors='replace')[-2000:]);return r.stdout
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
run('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2956'],M)
gen=['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2956',str(image),str(Path('V:/masseffect/me1-sw2/out/t2354-f41/sources'))]
run('generate',gen+[str(O)],M)
# The negative uses T2951 before general capture, with exactly the same sites.
old_commit='6ee456b00d2dbec52c6050958b39ddb33548c1c0'
old=subprocess.check_output(['git','show',old_commit+':tests/t2873/corpus.go'],cwd=W)
(C/'main.go').write_bytes(old.replace(b'func main(){',b'func corpusMain(){',1))
oldout=O/'previous';oldout.mkdir(exist_ok=True)
run('generate-old',gen+[str(oldout),str(O/'sites.json')],M)
assert [s['PC'] for s in json.loads((O/'sites.json').read_text())]==[s['PC'] for s in json.loads((oldout/'sites.json').read_text())]
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources');old_headers=json.loads(subprocess.check_output(['git','show','501ada9c:metadata/tasks/T2910/receipt.json'],cwd=W))['t2903_artifacts_preserved']
for name in ['recomp_context.h','flags.h']:
 assert sha(prior/name)==old_headers['sources'+chr(92)+name];(O/name).write_bytes((prior/name).read_bytes())
for src,name in [('tests/t2873/machine.h','machine.h'),('tests/t2873/clock.h','clock.h'),('tests/t2956/bank.cpp','bank.cpp')]:export(src,O/name)
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ['.h','.cpp']};linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+linux(O)]
run('build-x86',['wsl','-d','Ubuntu','--','g++','-std=c++17','-O2','-mavx2','-DGENERATE_ORACLE','-I'+linux(O),linux(O/'reference.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'oracle.elf')])
run('x86',['wsl','-d','Ubuntu','--',linux(O/'oracle.elf'),linux(O/'oracle.bin')])
run('build',cc+[linux(O/'candidate.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'paired.elf')])
q=['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf'),linux(O/'oracle.bin')]
a=run('qemu',q);b=run('qemu-repeat',q);assert a==b and b'disagreements=0' in a
run('build-old',cc+[linux(oldout/'candidate.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'old.elf')])
q[q.index(linux(O/'paired.elf'))]=linux(O/'old.elf');run('old-negative',q,expected=2)
assert b'DISAGREE pc=d807e2 op=VADDPS' in (O/'old-negative.stdout').read_bytes()
assert all(sha(O/n)==h for n,h in compiled.items())
run('constructor',[sys.executable,str(W/'tests/t2951/run.py'),str(O/'constructor')])
sites=json.loads((O/'sites.json').read_text())
inventory=json.loads((O/'inventory.json').read_text());assert inventory['Unique']==36498 and sum(inventory['ByOpcode'].values())==36521
assert len(inventory['ByOpcode'])==67
assert all(s['Snapshot']!=s['Ymm'] for s in sites)
assert {s['PC'] for s in sites}>={0xd807e2,0xd84497,0x8ac9c9,0x8ac9cd}
# Separate YMM paths are byte-identical between both emitted variants.
def cases(path):
 return dict((int(pc,16),body) for pc,body in __import__('re').findall(r'case 0x([0-9a-f]+)ULL:(.*?)(?=case 0x|default:)',path.read_text(),__import__('re').S))
new_cases,old_cases=cases(O/'candidate.cpp'),cases(oldout/'candidate.cpp')
assert all(new_cases[s['PC']]==old_cases[s['PC']] for s in sites if s['Ymm'])
old_log=(O/'old-negative.stdout').read_text();failures={int(pc,16):int(n) for pc,n in __import__('re').findall(r'SITE pc=([0-9a-f]+) op=\w+ cases=32 disagreements=(\d+)',old_log)}
assert all(failures[pc]==32 for pc in [0xd807e2,0xd84497,0x8ac9c9,0x8ac9cd])

r=dict(task='T2956',commit=commit,result='PASS_SHARED_XMM_X86_QEMU_REPEAT',source_blobs=blobs,compiled=compiled,commands=commands,sites=sites,inventory=inventory,previous_disagreements=failures,constructor_receipt_sha256=sha(O/'constructor/receipt.json'),helper_review='All 67 common XMM opcodes represented. Helpers may read destination as copied src1 (scalar arithmetic/minmax, per-lane packed/integer/bitwise/shift and unpack); src2 references are rewritten to immutable vex_src2 before copy. Unpack/pack helpers snapshot cross-lane input; QEMU has no remaining disagreements for these finite cases. No blanket numerical certification.',old_emitter=dict(commit=old_commit,blob_sha256=hashlib.sha256(old).hexdigest()),historical_commit=pin,rounding='FE_TONEAREST; native MXCSR=0x1f80; ARM64 FPCR=0',reuse='SwARc 9170ecc1 alias source temporary precedent, MIT Copyright 2026 JT.',limits=['Directed finite operands; no full MXCSR/exceptions/NaN equivalence, F4 runtime equivalence or performance claim.'],free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');meta=W/'metadata/tasks/T2956';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['result'])
