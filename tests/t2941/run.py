"""Directed constructor bank: real ELF RELA records, emitted instructions only."""
from pathlib import Path
import sys,subprocess,hashlib,json,tarfile,io,struct,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2941');O.mkdir(exist_ok=True)
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip();blobs={}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def export(rel,dst):
 b=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert b==(W/rel).read_bytes().replace(b'\r\n',b'\n'),rel;dst.write_bytes(b);blobs[rel]=hashlib.sha256(b).hexdigest()
export('tests/t2941/run.py',O/'recipe.py');export('tools/ps4elf.py',O/'ps4elf.py');sys.path.insert(0,str(O));from ps4elf import PS4Executable
elf=Path('V:/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/LTCG-BioGame.elf');p=PS4Executable(elf)
assert p.rep.sha256=='e6e610e7d4497e9b7867e9ca8288394499fba9cf7a9aed3c7bbeeca06bfa978b'
tags=p._dyn_tags();dyn=next(s for s in p.rep.segments if s.p_type==0x61000000)
# This canonical ELF retains nominal offsets from its packed origin. Use the
# reader-validated actual dynamic-table displacement for DYNLIBDATA too.
delta=p.rep.dyn_offset-next(s for s in p.rep.segments if s.p_type==2).p_offset;assert delta==0xc430
base=dyn.p_offset+delta;start=base+tags['SCE_RELA'][0];length=tags['SCE_RELASZ'][0];assert length%24==0 and start+length<=len(p.data)
records=[];guard_record=None;symbols=p.symbol_entries()
for offset in range(start,start+length,24):
 a,info,addend=struct.unpack_from('<QQq',p.data,offset);typ=info&0xffffffff;sym=info>>32
 if a==0x259ab00:guard_record=dict(offset=offset,target=a,type=typ,symbol=sym,name=symbols[sym][1],addend=addend)
 if a==0x259aaf0 or 0x2645000<=a<0x2645560:
  assert typ==8 and sym==0;records.append(dict(offset=offset,target=a,type=typ,symbol=sym,addend=addend))
assert next(r for r in records if r['target']==0x2645538)['addend']==0x24af0
assert next(r for r in records if r['target']==0x259aaf0)['addend']==0x2645558
assert guard_record['type']==1 and guard_record['name']=='f7uOxY9mM1U#3#F'
(O/'relocations.bin').write_bytes(b''.join(struct.pack('<QQ',r['target'],r['addend']) for r in records))
M=O/'module';M.mkdir(exist_ok=True);pin='3aaddf5876ceebf51df19b8449948d7ec2847fca'
raw=subprocess.check_output(['git','archive',pin,'tests/t2548/historical'],cwd=W)
with tarfile.open(fileobj=io.BytesIO(raw)) as t:t.extractall(M,filter='data')
M=M/'tests/t2548/historical';C=M/'cmd/t2941';C.mkdir(parents=True,exist_ok=True)
export('tests/t2873/corpus.go',C/'main.go');s=(C/'main.go').read_text().replace('func main(){','func corpusMain(){',1);(C/'main.go').write_text(s,newline='\n')
export('tests/t2941/fixture.go',C/'fixture.go');export('tests/t2873/corpus_test.go',C/'corpus_test.go');export('tests/t2910/emit_test.go',C/'emit_test.go')
commands=[]
def run(label,args,cwd=W,expected=0):
 r=subprocess.run(args,cwd=cwd,capture_output=True,timeout=240);(O/(label+'.stdout')).write_bytes(r.stdout);(O/(label+'.stderr')).write_bytes(r.stderr);commands.append(dict(label=label,args=args,returncode=r.returncode));assert r.returncode==expected,(label,r.stderr.decode(errors='replace')[-2000:]);return r.stdout
image=Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin');assert sha(image)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
run('go-test',['C:/Program Files/Go/bin/go.exe','test','-mod=vendor','./cmd/t2941'],M)
run('generate',['C:/Program Files/Go/bin/go.exe','run','-mod=vendor','./cmd/t2941',str(image),str(O/'constructor.cpp')],M)
prior=Path('V:/masseffect/me1-sw2/out/t2903/final/sources');old=json.loads(subprocess.check_output(['git','show','501ada9c:metadata/tasks/T2910/receipt.json'],cwd=W))['t2903_artifacts_preserved']
for name in ['recomp_context.h','flags.h']:
 assert sha(prior/name)==old['sources'+chr(92)+name];(O/name).write_bytes((prior/name).read_bytes())
for src,name in [('tests/t2873/machine.h','machine.h'),('tests/t2873/clock.h','clock.h'),('tests/t2941/bank.cpp','bank.cpp')]:export(src,O/name)
m=(O/'machine.h').read_text();m=m.replace('template<class T> struct CheckedMemory','void t2941_write(uint64_t,const void*,size_t);\ntemplate<class T> struct CheckedMemory');old_write='memcpy(c->mem_base+address,&value,sizeof value);';assert m.count(old_write)==1;m=m.replace(old_write,'t2941_write(address,&value,sizeof value);'+old_write);(O/'machine.h').write_text(m,newline='\n')
compiled={p.name:sha(p) for p in O.iterdir() if p.suffix in ['.h','.cpp']};linux=lambda p:'/mnt/v/'+str(p.resolve()).replace('\\','/')[3:]
cc=['wsl','-d','Ubuntu','--','/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-std=c++17','-O2','-static','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-fno-strict-aliasing','-I'+linux(O)]
run('build',cc+[linux(O/'constructor.cpp'),linux(O/'bank.cpp'),'-o',linux(O/'paired.elf')])
q=['wsl','-d','Ubuntu','--','qemu-aarch64-static','-cpu','max',linux(O/'paired.elf'),linux(image),linux(O/'relocations.bin')]
a=run('qemu',q);b=run('qemu-repeat',q);assert a==b and b'PASS stop=1cf49a0' in a
# Checker negative: leave the constructor-table slot wrong, keep first mismatch.
bad=[dict(r) for r in records];next(r for r in bad if r['target']==0x2645538)['addend']=0
(O/'bad-relocations.bin').write_bytes(b''.join(struct.pack('<QQ',r['target'],r['addend']) for r in bad))
run('negative',q[:-1]+[linux(O/'bad-relocations.bin')],expected=2)
assert b'FIRST_DISAGREEMENT active_pc=0 address_or_target=2645538' in (O/'negative.stderr').read_bytes()
assert all(sha(O/n)==h for n,h in compiled.items())
r=dict(task='T2941',commit=commit,result='PASS_DIRECTED_INITIALIZER_TO_FIRST_CONSTRUCTOR_IMPORT',source_blobs=blobs,compiled=compiled,commands=commands,elf=dict(path=str(elf),sha256=p.rep.sha256,dynlibdata_displacement=delta,relocations=records,guard_external=guard_record),fixture=dict(guard_cell='0x2f01000',guard_value='0x1234fedc5678ba90',initial_pc='0x20',initial_rsp='0x2faffc8',return_pc='0xb2'),historical_commit=pin,header_origin='T2903 headers checked against 501ada9c T2910 receipt',transformations=['corpus main renamed; fixture generates explicit PC cases from real image','machine.h CheckedMemory store observes guest writes before memcpy; semantics otherwise unchanged'],limits=['Directed C++ run with valid stack and external guard fixture, separate from E3 continuous startup.','Stops before import 0x1cf49a0; no handler, scheduler, full boot, native/F4 equivalence or performance claim.','Applies relevant actual ELF RELATIVE records for initializer tables and GOT list-end; external guard object explicitly fixture-bound.'],free_gb={d:shutil.disk_usage(d+':/').free/2**30 for d in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts={p.name:sha(p) for p in O.iterdir() if p.is_file()})
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');meta=W/'metadata/tasks/T2941';meta.mkdir(parents=True,exist_ok=True);(meta/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['result'])
