"""T3126 read-only ISA coverage and three-unit relocation binding."""
from pathlib import Path
import sys,subprocess,json,hashlib,re,struct,shutil
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'))
from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');C=Path(sys.argv[1]);O=R/'out/t3126';O.mkdir(exist_ok=True)
NRO=next(C.glob('*.nro'));assert len(list(C.glob('*.nro')))==1
v=json.loads((C/'verification.json').read_text());assert v['status']=='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING'
assert 'RESULT: PASS' in (C/'check_nro.log').read_text()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def put(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
if True: # Each reproduction rescans the actual final ELF; never trust a stale cached scan.
 subprocess.run([sys.executable,str(auditor),str(C/'switch-nx2.elf'),str(O/'final-isa.json')],check=True)
identity=load(C/'identity.json');inputs=identity['selected'];lines=(C/'switch.map').read_text().splitlines();loads={l[5:].strip() for l in lines if l.startswith('LOAD ') and l!='LOAD linker stubs'};assert loads==set(inputs)
for p,h in inputs.items():assert sha(p)==h,p
baseline=R/'out/t3086'
assert load(baseline/'receipt.json')['nro_sha256']=='049f7ae138955f3c2c8ed833c2527bc8826339da5df62c38fb78737fef507cb9'
audit=load(baseline/'receipt.json');assert audit['status']=='PASS_ISA_ONLY'
for name,h in audit['evidence'].items():assert sha(baseline/name)==h
old=load(R/'out/t3084/identity.json')['selected'];assert sha(R/'out/t3084/switch.map')==audit['map_sha256']
assert sha(R/'out/t3084/switch-nx2.elf')==audit['elf_sha256']
reference_inventory=load(baseline/'inheritance.json');assert old=={r['path']:r['sha256'] for r in reference_inventory['inherited']+reference_inventory['unbacked_covered_by_full_final_scan']}
oldloads={l[5:].strip() for l in (R/'out/t3084/switch.map').read_text().splitlines() if l.startswith('LOAD ') and l!='LOAD linker stubs'};assert oldloads==set(old)
preserved=[dict(path=p,sha256=h) for p,h in inputs.items() if h in set(old.values())];unbacked=[dict(path=p,sha256=h) for p,h in inputs.items() if h not in set(old.values())];assert len(preserved)==552 and len(unbacked)==3
oldar=R/'out/t3084/libvideocore-t3084.a';newar=next(Path(p) for p in inputs if Path(p).name.startswith('libvideocore-'));assert sha(oldar)==old[str(oldar)]
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';names=subprocess.check_output([ar,'t',str(oldar)],text=True).splitlines();newnames=subprocess.check_output([ar,'t',str(newar)],text=True).splitlines();assert names==newnames and len(names)==len(set(names))
memberrows=[]
for name in names:
 x=subprocess.check_output([ar,'p',str(oldar),name]);y=subprocess.check_output([ar,'p',str(newar),name]);same=x==y;assert same or name=='src__video_core__amdgpu__liverpool.cpp.o'
 memberrows.append(dict(member=name,sha256=hashlib.sha256(y).hexdigest(),inherited=same))
assert sum(not x['inherited'] for x in memberrows)==1
put('inheritance.json',dict(reference=str(baseline/'receipt.json'),reference_sha256=sha(baseline/'receipt.json'),inventory_sha256=sha(R/'out/t3084/identity.json'),inherited=preserved,unbacked_covered_by_full_final_scan=unbacked,archive_members=memberrows))
b,secs,syms,ph=read(C/'switch-nx2.elf');elfhash=sha(C/'switch-nx2.elf');nrohash=sha(NRO)
start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);kept={};dropped=set();section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and int(m[2],16)>0:
  if i>=start:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
  else:dropped.add((m[3],section))
rows=[];archive=str(newar);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
units=[]
for src,dst in load(C/'delta.json')['changes'].items():
 if dst.endswith('.o'):units.append(dict(member=Path(dst).name,path=dst,sha256=sha(dst)))
obj=O/'src__video_core__amdgpu__liverpool.cpp.o';obj.write_bytes(subprocess.check_output([ar,'p',archive,obj.name]))
units.append(dict(member=obj.name,path=str(obj),sha256=sha(obj)))
for idx,u in enumerate(units):
 name=u['member'];obj=Path(u['path']);key=archive+'('+name+')' if name in ('backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o') else str(obj)
 raw,ss,_,_=read(obj);assert sha(obj)==u['sha256']
 if key.startswith(archive):assert subprocess.check_output([ar,'p',archive,name])==raw
 patched=bytearray(raw);spans=[];discarded=[]
 for name,s in ss.items():
  if not s[2]&4 or not s[5]:continue
  if (key,name) not in kept:
   assert (key,name) in dropped,(key,name);discarded.append(name);continue
  addr,size=kept[(key,name)];assert size==s[5],(key,name,size,s[5])
  p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+size<=p[3]+p[5]);patched[s[4]:s[4]+size]=b[p[2]+addr-p[3]:p[2]+addr-p[3]+size];spans.append(dict(section=name,address=addr,bytes=size))
 linked=O/(str(idx)+'-linked.o');linked.write_bytes(patched)
 for f,label in [(obj,'input'),(linked,'linked')]:
  result=O/(str(idx)+'-'+label+'.json');p=subprocess.run([sys.executable,str(auditor),str(f),str(result)],capture_output=True,text=True);(O/(str(idx)+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,key
  a=load(result);assert not a['prohibited'] and not a['observed_sme_sve'],key
 assert spans;rows.append(dict(path=key,sha256=sha(obj),linked_sha256=sha(linked),spans=spans,discarded=discarded,all_executable_sections_accounted=True))
assert len(rows)==3;put('changed.json',rows)
# Run the established raw sweep/guard proof against the complete resolved executable.
shutil.copyfile(O/'final-isa.json',O/'isa.json');v=load(C/'verification.json');assert v['status']=='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING';check=(C/'check_nro.log').read_text();assert 'FAIL' not in check and 'PASS' in check;v.update(link='PASS',check_nro='PASS');put('verification.json',v)
subprocess.run([sys.executable,str(W/'scripts/t3126/final_checks.py'),'--verification',str(O/'verification.json'),'--elf',str(C/'switch-nx2.elf'),'--nro',str(NRO)],check=True)
# Established NRO segment binding, full executable segment coverage, exact libgcc patch proof.
s=(W/'scripts/t2041/binding_tail.py').read_text().replace("O/'F1-runtime-ME1.nro'","NRO").replace("O/'F1-runtime-ME1.elf'","C/'switch.elf'")
exec(compile(s,'binding_tail','exec'))
for p,h in inputs.items():assert sha(p)==h
assert sha(C/'switch-nx2.elf')==elfhash and sha(NRO)==nrohash
put('receipt.json',dict(task='T3126',status='PASS_ISA_ONLY',nro_sha256=nrohash,elf_sha256=elfhash,map_sha256=sha(C/'switch.map'),auditor_sha256=sha(auditor),inherited_inputs=len(preserved),unbacked_inputs_full_final_scan=len(unbacked),changed_objects=3,evidence={p.name:sha(p) for p in O.glob('*.json') if p.name!='receipt.json'},limits=['Directed prohibited ISA scan and accredited raw masks, not exhaustive architecture proof','No source provenance, physical execution, performance or full replay claim','All unbacked linked executable bytes covered by full final scan; discarded code cannot execute','NRO generated header 0x10..0x80 excluded via verified branch; assets outside executable coverage']))
print('PASS_ISA_ONLY',nrohash,len(preserved),len(unbacked),flush=True)
