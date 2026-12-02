"""Read-only F0 input identity, changed-object section binding, and ELF/NRO ISA coverage.
Run in Ubuntu: python3 binding.py. scan.py independently produces the full ISA scan.
"""
from pathlib import Path
import hashlib,json,re,struct,subprocess
from elf import read
from archive import members
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1980-f0';E=O/'isa-evidence-t1985';E.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for z in iter(lambda:f.read(4*1024*1024),b''):h.update(z)
 return h.hexdigest()
def put(n,v):(E/n).write_text(json.dumps(v,indent=2)+'\n')
v=load(O/'verification.json');idx=load(O/'link-index.json')
for k,x in v['artifacts'].items():assert sha(O/k)==x['sha256']
b,secs,syms,ph=read(O/'F0-base133-ME1-nx2.elf')
manifest=load(R/'out/139-no-stack-dmb/base-133-manifest.json')
assert sha(R/'out/139-no-stack-dmb/base-133-manifest.json')=='f3f9ab5e9dc5235dfdb422bf0323a4048990cb647a6bd083ef783691fd6792cb'
base=load(R/'out/133-savedata-names-prepared/isa-final.json');assert base['status']=='PASS'
assert manifest['base_elf_sha256']==base['hashes']['elf_sha256']
for name,key in [('133-savedata-names-ME1-nx2.elf','elf_sha256'),('133-savedata-names-ME1.nro','nro_sha256')]:assert sha(R/'out/133-savedata-names-prepared'/name)==base['hashes'][key]
ml=(O/'F0-base133-ME1.map').read_text().splitlines();loads=[x.strip() for x in ml if x.startswith('LOAD ')]
assert loads==idx['LOAD_inventory'] and len(loads)==554
paths=[x[5:] for x in loads]
corpus={x['path']:x['sha256'] for x in manifest['corpus_objects_466']}
assert corpus==idx['corpus'] and len(corpus)==466
for p,h in corpus.items():assert sha(p)==h and p in paths,(p,sha(p),h,p in paths)
base_runtime={Path(x['path']).name:x['sha256'] for x in manifest['runtime_objects_66']}
archives=dict(idx['effective_archives']);basearchives=manifest['effective_archives_14']
historical_renderer=next(p for p in archives if Path(p).name=='libshadps4_videocore_sw2.a')
archives.pop(historical_renderer)
renderer=next(p for p in paths if Path(p).name=='libvideocore.a')
archives[renderer]=sha(renderer)
for p,h in archives.items():assert sha(p)==h and p in paths,(p,sha(p),h,p in paths)
rm=members(renderer);assert len(rm)==187
baserenderer=next(p for p in basearchives if Path(p).name=='libshadps4_videocore_sw2.a')
assert sha(baserenderer)==basearchives[baserenderer]
brm=members(baserenderer)
changed=[];preserved=[]
for u in idx['units']:
 p=R/u['selected_artifact'];assert sha(p)==u['selected_sha256']
 if u['group']=='runtime':
  assert str(p) in paths
  assert u['historical']['reference_sha256']==base_runtime[u['unit']]
  provider=str(p)
 else:
  assert rm[u['unit']]==p.read_bytes();provider=renderer+'('+u['unit']+')'
  assert hashlib.sha256(brm[u['unit']]).hexdigest()==u['historical']['reference_sha256']
 target=preserved if u['selected_sha256']==u['historical']['reference_sha256'] else changed
 target.append(dict(**u,provider=provider))
assert len(changed)+len(preserved)==253
# External SDK/archive identities inherited by baseline hash, not source provenance.
external=[]
for p,h in archives.items():
 if p==renderer:continue
 assert basearchives[p]==h;external.append(dict(path=p,sha256=h))
accounted=set(corpus)|set(archives)|{str(R/u['selected_artifact']) for u in idx['units'] if u['group']=='runtime'}
crts=[]
for p in paths:
 if p in accounted or p=='linker stubs':continue
 assert Path(p).name in ('crti.o','crtbegin.o','crtend.o','crtn.o','kaihen-jit.o')
 # Baseline CRTs use identical paths; compare actual files to accredited identity evidence.
 crts.append(dict(path=p,sha256=sha(p)))
oldcrts=load(R/'out/night-20261201/C-profiler-on133/crt-inputs.json')
assert {x['path']:x['sha256'] for x in crts}=={x['path']:x['sha256'] for x in oldcrts}
put('input-preservation.json',dict(corpus_preserved=len(corpus),units_preserved=preserved,units_changed=changed,external_archives=external,CRT=crts,LOAD_count=len(loads),all_loads_accounted=True))
# Every executable input section is retained or explicitly discarded, including split map rows.
start=next(i for i,l in enumerate(ml) if 'Linker script and memory map' in l)
kept=[];dropped=[];section=''
for i,l in enumerate(ml):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m:(kept if i>=start else dropped).append((section,int(m[1],16),int(m[2],16),m[3]))
reports=[]
for u in changed:
 ob,os,_,_=read(R/u['selected_artifact']);spans=[]
 for section,addr,size,owner in kept:
  if owner!=u['provider'] or not size:continue
  s=os.get(section)
  if not s or not s[2]&4:continue
  assert size==s[5],(u['unit'],section,size,s[5])
  assert any(p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5] for p in ph)
  spans.append(dict(section=section,address=hex(addr),bytes=size))
 allx={n for n,s in os.items() if s[2]&4 and s[5]};kx={x['section'] for x in spans};dx={n for n,addr,size,owner in dropped if owner==u['provider'] and size}
 assert allx<=kx|dx,(u['unit'],allx-kx-dx)
 reports.append(dict(unit=u['unit'],provider=u['provider'],sha256=u['selected_sha256'],linked_spans=spans,discarded=sorted(allx-kx),all_executable_sections_accounted=True,ISA='All retained bytes scanned in final ELF, including resolved instructions; discarded code cannot reach NRO'))
put('changed-object-binding.json',reports)
exec((Path(__file__).parent/'binding_tail.py').read_text())
put('binding-complete.json',dict(status='PASS',changed_units=len(changed),preserved_units=len(preserved),all_554_LOAD_inputs_accounted=True,complete_final_ELF_scan_required=True))
print('BINDING_PASS',len(changed),len(preserved),flush=True)
