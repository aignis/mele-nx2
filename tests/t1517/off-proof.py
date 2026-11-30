from pathlib import Path
import subprocess,hashlib,json,sys
O=Path(__file__).resolve().parent.parent;W=Path('/home/icasula/e1-t1517-safe-dispatch');B=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus');Q=O/'tests/off';Q.mkdir(exist_ok=True)
sys.path.insert(0,str(O/"tests"));from elf_equivalence import elf_view
sys.path.insert(0,str(W/'tools'));from safe_dispatch_corpus import transform
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';objcopy='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy';rows=[]
for src,ref in [(B/'code_000.s',B/'code_000.o'),(O.parent/'127-cpu-jumptables/t1511/code_008.s',O.parent/'127-cpu-jumptables/objects/code_008.o'),(O.parent/'126-cpu-jumptable/code_111.s',O.parent/'126-cpu-jumptable/objects/code_111.o')]:
 new,m=transform(src.read_text());dest=Q/(src.stem+'.S');dest.write_text(new);out=Q/(src.stem+'.o');r=subprocess.run([cc,'-c','-x','assembler-with-cpp','-mcpu=cortex-a78c+crypto',str(dest),'-o',str(out)],capture_output=True,text=True);assert r.returncode==0,r.stderr
 for p,label in [(ref,'reference'),(out,'off')]:subprocess.run([objcopy,'-O','binary','--only-section=.text',str(p),str(Q/(src.stem+'-'+label+'.text'))],check=True)
 old=(Q/(src.stem+'-reference.text')).read_bytes();off=(Q/(src.stem+'-off.text')).read_bytes();assert old==off,src
 a,b=elf_view(ref),elf_view(out);assert a==b,('ELF payload/relocations/symbol identity mismatch',src)
 rows.append(dict(source=str(src),reference=str(ref),reference_sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),off_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),whole_object_identical=ref.read_bytes()==out.read_bytes(),text_identical=True,payload_relocations_symbols_identical=True,text_bytes=len(old),jump_hooks=m['jump_hooks'],call_hooks=m['call_hooks'],entries=m['entries'],continuations=m['continuations']))
(O/'tests/off-proof.json').write_text(json.dumps(rows,indent=2));print(rows)
