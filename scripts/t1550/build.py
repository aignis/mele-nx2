from pathlib import Path
import sys,json,hashlib,subprocess,concurrent.futures,time
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu');B=R/'out/t1550';B.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'tools'));from bounded_dispatch_corpus import transform
sys.path.insert(0,'/mnt/v/masseffect/me1-sw2/out/130-safe-dispatch/tests');from elf_equivalence import elf_view
CC='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
refs=[Path(s) for s in Path('/mnt/v/masseffect/me1-sw2/out/127-jumptable-corpus-prepared/corpus.rsp').read_text().splitlines()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def job(ref):
 src=ref.with_suffix('.s')
 if ref.name=='code_008.o':src=O.parent/'127-cpu-jumptables/t1511/code_008.s'
 if ref.name=='code_111.o':src=O.parent/'126-cpu-jumptable/code_111.s'
 text=src.read_text();new,m=transform(text);dest=B/ref.with_suffix('.S').name;dest.write_text(new)
 # Removing inserted conditional branches must recover original lines exactly.
 recovered=[];stack=[];active=True
 for l in new.splitlines(keepends=True):
  if l.startswith('#if defined(LIFT_SAFE_DISPATCH)'):stack.append(active);active=False
  elif l=='#else\n':active=stack[-1] and not active
  elif l=='#endif\n':active=stack.pop()
  elif active:recovered.append(l)
 assert ''.join(recovered)==text,('outside hooks changed',src)
 for mode in ['off','on']:
  obj=B/(ref.stem+'-'+mode+'.o');cmd=[CC,'-c','-x','assembler-with-cpp','-mcpu=cortex-a78c+crypto']+(['-DLIFT_SAFE_DISPATCH=1'] if mode=='on' else [])+[str(dest),'-o',str(obj)]
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,(ref.name,mode,p.stderr[-2000:])
  if mode=='off':assert elf_view(obj)==elf_view(ref),('OFF object mismatch',ref)
 (B/(ref.stem+'.json')).write_text(json.dumps(m))
 return dict(name=ref.name,source=str(src),source_sha256=sha(src),reference=str(ref),reference_sha256=sha(ref),object=str(B/(ref.stem+'-on.o')),object_sha256=sha(B/(ref.stem+'-on.o')),off_equivalent=True,outside_hooks_exact=True,hooks=len(m['hooks']),certified=len(m['rows']),rejected=len(m['proof'])-len(m['rows']))
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
 for row in pool.map(job,refs):
  rows.append(row)
  if len(rows)%20==0:print('verified',len(rows),flush=True)
(O/'corpus-binding.json').write_text(json.dumps(rows,indent=2));print('DONE',len(rows),sum(x['hooks'] for x in rows),sum(x['certified'] for x in rows),flush=True)
