"""Generate overlapping PCs independently and compare QEMU against x86 stack oracle."""
from pathlib import Path
import subprocess,hashlib,tarfile,io,json,sys,time,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2910');O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
def export(rel,dst):
 raw=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert raw== (W/rel).read_bytes().replace(b'\r\n',b'\n'),rel
 dst.write_bytes(raw);blobs[rel]=hashlib.sha256(raw).hexdigest()
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2910';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
for src,dst in [('tests/t2910/fixture.go','fixture.go'),('tests/t2910/emit_test.go','emit_test.go'),('tests/t2873/corpus_test.go','corpus_test.go')]:export(src,C/dst)
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
commands=[]
def cmd(label,args,cwd=W,timeout=240):
 start=time.monotonic();r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=timeout);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr)
 commands.append(dict(label=label,command=args,returncode=r.returncode,seconds=time.monotonic()-start));assert r.returncode==0,(label,r.stderr.decode(errors='replace')[-2500:]);return r.stdout
cmd('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2910'],M)
cmd('generate',['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2910',str(image),str(O/'overlap.cpp')],M)
# Preserve exact T2903 corrected helpers and checked-memory hooks; timing candidate untouched.
prior=json.loads(Path('V:/masseffect/me1-sw2/out/t2903/final/sources-sha256.json').read_text())
for n in ['machine.h','recomp_context.h','flags.h']:
 p=Path('V:/masseffect/me1-sw2/out/t2903/final/sources')/n;assert sha(p)==prior[n];(O/n).write_bytes(p.read_bytes())
for n in ['bank.cpp','oracle.cpp','oracle.S']:export('tests/t2910/'+n,O/n)
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ('.h','.cpp','.S')}
cmd('build-oracle',['wsl','-d','Ubuntu','--','g++','-O2',linux(O/'oracle.cpp'),linux(O/'oracle.S'),'-o',linux(O/'oracle.elf')])
cmd('x86-oracle',['wsl','-d','Ubuntu','--',linux(O/'oracle.elf'),linux(O/'oracle.bin')])
cmd('build-native',['wsl','-d','Ubuntu','--','g++','-std=c++17','-O2','-fno-strict-aliasing','-I'+linux(O),linux(O/'bank.cpp'),linux(O/'overlap.cpp'),'-o',linux(O/'native.elf')])
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-static','-I'+linux(O)]
cmd('build-arm64',cc+[linux(O/'bank.cpp'),linux(O/'overlap.cpp'),'-o',linux(O/'arm64.elf')])
for entry in ['133f80d','133f80f','133f810']:
 native=cmd('native-'+entry,['wsl','-d','Ubuntu','--',linux(O/'native.elf'),linux(O/'oracle.bin'),entry])
 arm=cmd('qemu-'+entry,['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'arm64.elf'),linux(O/'oracle.bin'),entry]);assert native==arm,entry
for n,h in compiled.items():assert sha(O/n)==h
receipt=dict(task='T2910',commit=commit,historical_lifter_commit=pin,source_blobs=blobs,compiled=compiled,commands=commands,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),image_sha256=sha(image),result='PASS_THREE_SEPARATE_OVERLAPPING_ENTRIES_NATIVE_AND_QEMU',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['result'])
