"""Pinned emitted startup plus local libc RET. No game bytes enter Git."""
from pathlib import Path
import sys,subprocess,hashlib,json,tarfile,io,struct,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2935');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def export(rel,dst):
 b=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert b==(W/rel).read_bytes().replace(b'\r\n',b'\n'),rel;dst.write_bytes(b);blobs[rel]=hashlib.sha256(b).hexdigest()
export('tests/t2935/run.py',O/'recipe.py');export('runtime/cpp/guest_provider.h',O/'guest_provider.h');export('tools/ps4elf.py',O/'ps4elf.py');sys.path.insert(0,str(O));from ps4elf import PS4Executable
root=Path('V:/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100')
game=PS4Executable(root/'ME1/LTCG-BioGame.elf');lib=PS4Executable(root/'sce_module/libc.prx')
assert game.rep.sha256=='e6e610e7d4497e9b7867e9ca8288394499fba9cf7a9aed3c7bbeeca06bfa978b' and game.rep.e_entry==0x80
assert lib.rep.sha256=='0b0cd7be2ac6715ecc59d71ce191bf42d30e6aa38e9f979c61a7fb650536318d'
# SCE table pointers are offsets into DYNLIBDATA. The general reader's old
# absolute-offset heuristic does not handle this SELF; resolve the segment block.
seg=next(s for s in lib.rep.segments if s.p_type==0x61000000)
blocks=[b for b in lib.rep.blocks if b.seg_id==seg.idx and b.file_size==seg.p_filesz];assert len(blocks)==1
base=blocks[0].file_offset;tags=lib._dyn_tags();st=base+tags['SCE_STRTAB'][0];sy=base+tags['SCE_SYMTAB'][0]
symbols=[]
for i in range(tags['SCE_SYMTABSZ'][0]//24):
 name,info,other,section,value,size=struct.unpack_from('<IBBHQQ',lib.data,sy+24*i)
 text=lib.cstr(st+name)
 if text.startswith('bzQExy189ZI#'):symbols.append((i,text,info,section,value,size))
assert symbols==[(2096,'bzQExy189ZI#E#A',0x12,3,0xa71b0,1)]
module=tags['SCE_MODULE_INFO'][0];assert lib.cstr(st+(module&0xffffffff))=='libc'
exportlib=next(v for v in tags['SCE_EXPORT_LIB'] if v>>48==4)
assert lib.cstr(st+(exportlib&0xffffffff))=='libc' and (exportlib>>32)&65535==1
imp=next(x for x in game.symbol_entries() if x[1].startswith('bzQExy189ZI#'))
assert imp[1]=='bzQExy189ZI#4#2' and imp[2]==0
assert next(x for x in game.rep.needed_modules if x['id']==54)['name']=='libc'
assert next(x for x in game.rep.import_libs if x['id']==56)==dict(name='libc',version=1,id=56)
# Metadata matches independent file-local IDs by resolved names, never by ordinal.
load=next(s for s in lib.rep.segments if s.p_type==1 and s.p_vaddr<=0xa71b0<s.p_vaddr+s.p_filesz)
block=next(b for b in lib.rep.blocks if b.seg_id==load.idx and b.file_size==load.p_filesz)
offset=block.file_offset+0xa71b0-load.p_vaddr;assert offset==0xa8300
provider=lib.data[offset:offset+1];assert provider==bytes([0xc3]);(O/'provider.bin').write_bytes(provider)
(O/'identity.h').write_text('static const lift_cpp::GuestImport imports[]={{0x1cf6380,{"bzQExy189ZI","libc","libc",1}}};\nstatic const lift_cpp::GuestExport exports[]={{{"bzQExy189ZI","libc","libc",1},0x400a71b0}};\n')
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2935';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
export('tests/t2935/fixture.go',C/'fixture.go');export('tests/t2873/corpus_test.go',C/'corpus_test.go');export('tests/t2910/emit_test.go',C/'emit_test.go')
commands=[]
def run(label,args,cwd=W,expected=0):
 r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=240);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr);commands.append(dict(label=label,args=args,returncode=r.returncode));assert r.returncode==expected,(label,r.stderr.decode(errors='replace')[-2000:]);return r.stdout
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
run('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2935'],M)
run('generate',['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2935',str(image),str(O/'provider.bin'),str(O/'startup.cpp')],M)
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources')
old=json.loads(subprocess.check_output(['git','show','501ada9c:metadata/tasks/T2910/receipt.json'],cwd=W))['t2903_artifacts_preserved']
for name in ['recomp_context.h','flags.h']:
 assert sha(prior/name)==old['sources'+chr(92)+name];(O/name).write_bytes((prior/name).read_bytes())
for src,name in [('tests/t2873/machine.h','machine.h'),('tests/t2873/clock.h','clock.h'),('runtime/cpp/guest_provider.h','guest_provider.h'),('tests/t2935/bank.cpp','bank.cpp')]:export(src,O/name)
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ['.h','.cpp']}
linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+linux(O)]
run('build',cc+[linux(O/'startup.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'paired.elf')])
a=run('qemu',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);b=run('qemu-repeat',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf')]);assert a==b
assert b'CONTINUOUS_PASS' in a and b'RET_PASS cases=128' in a
run('unresolved',['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf'),'missing'],expected=2)
assert b'UNRESOLVED pc=1cf6380' in (O/'unresolved.stderr').read_bytes()
assert all(sha(O/n)==h for n,h in compiled.items())
r=dict(task='T2935',commit=commit,result='PASS_CONTINUOUS_ELF_ENTRY_TO_ATEXIT',source_blobs=blobs,compiled=compiled,commands=commands,provider=dict(path=str(lib.path),sha256=lib.rep.sha256,symbol=2096,nid='bzQExy189ZI',module='libc',library='libc',version=1,relative_pc='0xa71b0',mapped_pc='0x400a71b0',self_offset='0xa8300',code_sha256=sha(O/'provider.bin'),source='Local game module; proprietary game code excluded from Git'),importer=dict(path=str(game.path),sha256=game.rep.sha256,symbol=441,entry='0x80',site='0x1cf6380',library_id=56,module_id=54),historical_commit=pin,header_origin='out/t2903/final/sources; preserved context and flags',limits=['Directed startup slice only, stops BEFORE atexit provider. No scheduler, complete boot, NRO or performance claim.','Fixture initial args/stack are valid guest memory; production arena initialization is not exercised.','Guest provider code mapped at base 0x40000000; only verified single-RET export is emitted; unresolved or ambiguous identities reject.'],free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');meta=W/'metadata/tasks/T2935';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['result'])
