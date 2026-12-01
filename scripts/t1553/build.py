from pathlib import Path
import sys,json,re,subprocess,hashlib,concurrent.futures
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-cpu-pie');OLD=O.parent/'130-bounded-cpu';B=R/'out/t1553';B.mkdir(exist_ok=True,parents=True);V1=Path('/home/icasula/e1-t1550-bounded/out/t1550')
sys.path.insert(0,'/mnt/v/masseffect/me1-sw2/out/130-safe-dispatch/tests');from elf_equivalence import elf_view
# elf_equivalence belongs to the pinned T1517 package, not the CPU package.
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def job(row):
 name=row['name'];stem=Path(name).stem;src=V1/(stem+'.S');old=src.read_text();new=old.replace('lift_safe_row.','lift_safe_v2_row.').replace('lift_bounded_tail.','lift_bounded_v2_tail.')
 new=re.sub(r'^.quad (0x[0-9a-f]+), (0x[0-9a-f]+), (L_fn_[^\n]+)\n.word 2, 2$',r'.quad \1, \2\n.quad \3 - .\n.word 2, 0x32500002',new,flags=re.M)
 new=re.sub(r'^.quad (0x[0-9a-f]+), (0x[0-9a-f]+), (L_bounded_normal_[^\n]+)$',r'.quad \1, \2\n.quad \3 - .\n.quad 0x32544c494154',new,flags=re.M)
 assert old.split('.section lift_safe_row.')[0]==new.split('.section lift_safe_v2_row.')[0]
 dest=B/(stem+'.S');dest.write_text(new);obj=B/name
 p=subprocess.run([cc,'-c','-x','assembler-with-cpp','-mcpu=cortex-a78c+crypto','-DLIFT_SAFE_DISPATCH=1',str(dest),'-o',str(obj)],capture_output=True,text=True);assert p.returncode==0,(name,p.stderr[-1000:])
 before,after=elf_view(OLD/row['package_object']),elf_view(obj)
 def relevant(v):return ({k:b for k,b in v[0].items() if not k.startswith('lift_')},[r for r in v[1] if 'lift_' not in r[0]],v[2])
 assert relevant(before)==relevant(after),('outside metadata changed',name)
 if stem in ['code_000','code_008','code_111']:
  off=B/(stem+'-off.o');subprocess.run([cc,'-c','-x','assembler-with-cpp','-mcpu=cortex-a78c+crypto',str(dest),'-o',str(off)],check=True);assert elf_view(off)==elf_view(Path(row['reference']))
 return dict(name=name,reference=row['reference'],reference_sha256=row['reference_sha256'],v1_object_sha256=row['object_sha256'],v1_source_sha256=sha(src),object_sha256=sha(obj),object=str(obj),package_object='objects/'+name,outside_metadata_exact=True,off_equivalence_inherited=True)
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
 for row in pool.map(job,json.loads((OLD/'composition-binding.json').read_text())['corpus']):
  rows.append(row)
  if len(rows)%50==0:print('verified metadata-only',len(rows),flush=True)
(O/'corpus-binding.json').write_text(json.dumps(rows,indent=2));print('DONE',len(rows),flush=True)
