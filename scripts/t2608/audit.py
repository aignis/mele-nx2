"""Incremental ISA of four changed units, binding every kept code section to ELF."""
from pathlib import Path
import sys,json,hashlib,subprocess,re,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2')
S=R/'out/t2608/final';O=R/'out/t2608/isa';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def put(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
sys.path.insert(0,str(W/'scripts/t2422'));from elf import inspect
sys.modules.pop('elf');sys.path.insert(0,str(W/'scripts/t2041'));from elf import read as readelf
v=read(S/'verification.json');before={n:sha(S/n) for n in v['artifacts']['switch']}
assert before==v['artifacts']['switch']
identity=read(S/'identity.json');base=read(R/'out/t2567-final-owners/identity.json')['selected']['switch']
expected={identity['replacements'].get(p,p):sha(identity['replacements'].get(p,p)) for p in base}
assert expected==identity['selected']['switch']
for p,h in base.items():assert sha(p)==h
for p,h in expected.items():assert sha(p)==h
inherited=R/'out/t2567-final-owners-isa/receipt.json'
assert read(inherited)['status']=='PASS_INCREMENTAL_ISA_ONLY'
auditor=R/'out/133-savedata-names-isa/audit.py'
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
# Verify the complete archive member delta before inheriting the other members.
import ast
origin=(W/'scripts/t2525/audit.py').read_text()
node=next(n for n in ast.parse(origin).body if isinstance(n,ast.FunctionDef) and n.name=='archive')
exec(compile(ast.Module(body=[node],type_ignores=[]),str(W/'scripts/t2525/audit.py'),'exec'))
old_archive=R/'out/t2567-final/libvideocore-t2567.a';new_archive=R/'out/t2608/libvideocore-t2608.a'
aa=archive(old_archive);bb=archive(new_archive)
assert aa.keys()==bb.keys()
assert [n for n in aa if aa[n]!=bb[n]]==['backend.cpp.o']
assert bb['backend.cpp.o']==next(Path(x['path']) for x in identity['objects'] if x['member']=='backend.cpp.o').read_bytes()
put('archive.json',dict(changed=['backend.cpp.o'],preserved=len(aa)-1,old_sha256=sha(old_archive),new_sha256=sha(new_archive)))
del aa,bb
lines=(S/'switch.map').read_text().splitlines()
loads={l[5:].strip() for l in lines if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
baseloads={l[5:].strip() for l in (R/'out/t2567-final-owners/switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'}
expectloads={identity['replacements'].get(p,p) for p in baseloads}
assert loads==expectloads,(loads-expectloads,expectloads-loads)
b,secs,syms,ph=readelf(S/'switch-nx2.elf')
start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l)
results=[]
for row in identity['objects']:
 obj=Path(row['path']);name=row['member'];raw,os,_,_=readelf(obj)
 owner=str(R/'out/t2608/libvideocore-t2608.a')+'('+name+')' if name=='backend.cpp.o' else str(obj)
 section='';kept={};dropped=set();stubs=[]
 for i,line in enumerate(lines):
  m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
  if m:section=m[1]
  m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
  if not m:continue
  addr,z,o=int(m[1],16),int(m[2],16),m[3]
  if o==owner and z:
   if i<start:dropped.add(section)
   elif section in os:
    assert section not in kept,(name,section);kept[section]=(addr,z)
  if i>=start and z and (o=='linker stubs' or ('veneer' in o.lower() and not o.endswith('.o'))):stubs.append(line)
 assert not stubs,stubs
 linked=bytearray(raw);spans=[]
 for n,s in os.items():
  if not s[2]&4 or not s[5]:continue
  assert n in kept or n in dropped,(name,n)
  if n not in kept:continue
  addr,z=kept[n];assert z==s[5]
  p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5])
  value=b[p[2]+addr-p[3]:p[2]+addr-p[3]+z];assert len(value)==z
  linked[s[4]:s[4]+z]=value;spans.append(dict(section=n,address=addr,bytes=z))
 final=O/(name+'.linked.o');final.write_bytes(linked)
 scans=[]
 prior=read(R/'out/t2595/isa/receipt.json')
 previous=next(x for x in prior['units'] if x['member']==name)
 for kind,p in [('input',obj),('linked',final)]:
  oldscan=next(x for x in previous['scans'] if x['kind']==kind)
  if sha(p)==oldscan['sha256']:
   scans.append(dict(**oldscan,reused_receipt='out/t2595/isa/receipt.json'));continue
  d=inspect(p);dest=O/(name+'.'+kind+'.json')
  subprocess.run([sys.executable,str(auditor),str(p),str(dest)],check=True)
  a=read(dest);assert not a['prohibited'] and not a['observed_sme_sve'] and not d['raw_forbidden_hits']
  assert a['decoded_words']==d['raw_executable_words'];scans.append(dict(kind=kind,words=a['decoded_words'],sha256=sha(p)))
 assert spans,name
 results.append(dict(member=name,owner=owner,spans=spans,scans=scans))
put('inputs.json',dict(inherited_receipt=str(inherited),inherited_sha256=sha(inherited),selected=expected,loads=sorted(loads)))
c=dict(root=str(R),output=str(O),elf=str(S/'switch-nx2.elf'),raw_elf=str(S/'switch.elf'),nro=str(S/'F4-22-flip-ME1.nro'),map=str(S/'switch.map'),verification=str(O/'verification-adapter.json'))
assert 'RESULT: PASS' in (S/'check_nro.log').read_text()
put('verification-adapter.json',dict(check_nro='PASS_STRUCTURAL',artifacts={n:dict(sha256=h) for n,h in before.items()}));put('config.json',c)
subprocess.run([sys.executable,str(W/'scripts/t2440/tls.py'),'--elf',c['elf'],'--map',c['map'],'--output',str(O/'dispatch-tls.json')],check=True)
subprocess.run([sys.executable,str(W/'scripts/t2437/guards.py'),'--config',str(O/'config.json')],check=True)
tail=(W/'scripts/t2041/binding_tail.py').read_text().replace("(O/'F1-runtime-ME1.nro')","Path(c['nro'])").replace("(O/'F1-runtime-ME1.elf')","Path(c['raw_elf'])")
exec(tail,dict(Path=Path,struct=struct,R=R,O=S,E=O,b=b,secs=secs,syms=syms,ph=ph,put=put,sha=sha,c=c))
assert before=={n:sha(S/n) for n in before}
put('receipt.json',dict(task='T2608',status='PASS_INCREMENTAL_ISA_ONLY',candidate=before,units=results,forbidden=0,observed_sme_sve=0,new_veneers=0,limits=['ISA only; inherited owners LOAD inputs by hash','Controlled ARM64 QEMU, not final Horizon image execution','Known inherited guarded libgcc instructions retained']))
print('PASS incremental ISA and final NRO/ELF binding',flush=True)
