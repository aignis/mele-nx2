from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');S=R/'out/t2656';O=S/'isa';O.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read as elfread
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(c,n):
 with (O/n).open('w')as f:subprocess.run(list(map(str,c)),stdout=f,stderr=subprocess.STDOUT,check=True)
lib=R/'out/t2656/libvideocore-t2656.a';assert sha(lib)==json.loads((S/'archive.json').read_text())['sha256']

auditor=R/'out/133-savedata-names-isa/audit.py';assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
B=O/'members';B.mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',lib],cwd=B,check=True)
identity=json.loads((S/'identity.json').read_text());objects=json.loads((S/'objects.json').read_text())['objects']
runtime={x['path']:x['member'] for x in objects if x['member'] not in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']}
import shutil
for p,n in runtime.items():shutil.copy2(p,B/n)
inputlib=O/'all-new-inputs.a';run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',inputlib,*sorted(B.iterdir())],'input-ar.log')
run(['python3',auditor,inputlib,O/'input.json'],'input.log');a=json.loads((O/'input.json').read_text());assert not a['prohibited'] and not a['observed_sme_sve']
b,secs,syms,ph=elfread(S/'switch-nx2.elf');lines=(S/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map' in l)
section='';kept={};dropped={};stubs=[]
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if not m:continue
 addr,z,owner=int(m[1],16),int(m[2],16),m[3]
 if i>=start and z and (owner=='linker stubs' or 'veneer' in owner.lower() and not owner.endswith('.o')):stubs.append(l)
 if z and (owner in runtime or owner.startswith(str(lib)+'(') and owner.endswith(')')):
  member=runtime[owner] if owner in runtime else owner[len(str(lib))+1:-1]
  if i<start:dropped.setdefault(member,set()).add(section)
  else:
   assert section not in kept.setdefault(member,{}),(member,section)
   kept[member][section]=(addr,z)
assert not stubs,stubs
rows=[]
for obj in B.iterdir():
 raw,ss,_,_=elfread(obj);linked=bytearray(raw);spans=[]
 for n,s in ss.items():
  if not s[2]&4 or not s[5]:continue
  if n not in kept.get(obj.name,{}):
   assert n in dropped.get(obj.name,set()) or obj.name not in kept,(obj.name,n)
   continue
  addr,z=kept[obj.name][n];assert z==s[5],(obj.name,n,z,s[5])
  p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);value=b[p[2]+addr-p[3]:p[2]+addr-p[3]+z];assert len(value)==z
  linked[s[4]:s[4]+z]=value;spans.append(dict(section=n,address=addr,bytes=z))
 h=sha(obj);obj.write_bytes(linked);rows.append(dict(member=obj.name,input_sha256=h,linked_sha256=sha(obj),spans=spans))
linkedlib=O/'linked-renderer.a';run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',linkedlib,*sorted(B.iterdir())],'ar.log')
run(['python3',auditor,linkedlib,O/'linked.json'],'linked.log');la=json.loads((O/'linked.json').read_text());assert not la['prohibited'] and not la['observed_sme_sve'];assert a['decoded_words']==la['decoded_words']
save('binding.json',rows)
run(['python3',W/'scripts/t2440/tls.py','--elf',S/'switch-nx2.elf','--map',S/'switch.map','--output',O/'tls.json'],'tls.log')
oldmap=R/'out/t2608/final/switch.map'
oldpaths={l[5:].strip() for l in oldmap.read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
oldpaths={p for p in oldpaths if Path(p).name!='libvulkan.a'}
expected={identity['replacements'].get(p,p):sha(identity['replacements'].get(p,p)) for p in oldpaths}
expected.update({p:sha(p) for p in identity['added']})
loads={l[5:].strip()for l in lines if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'}
assert loads==set(expected),(loads-set(expected),set(expected)-loads)
for p,h in expected.items():assert sha(p)==h,p
save('loads.json',expected)
save('receipt.json',dict(task='T2663',status='PASS_INCREMENTAL_RENDERER_ISA',library_sha256=sha(lib),input_words=a['decoded_words'],linked_words=la['decoded_words'],members=len(rows),linked_spans=sum(len(x['spans'])for x in rows),new_veneers=stubs,forbidden=0,observed_sme_sve=0,artifacts={n:sha(S/n)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-22-flip-trace-ME1.nro']},inherited='Functional flip1fb432c7 unchanged LOAD inputs inherited; changed capture runtime units and two renderer members final-byte audited. Original driver0860cb73, no V1/R1/R3/T2592. Physical behavior unmeasured'))
print('PASS_INCREMENTAL_RENDERER_ISA',flush=True)
