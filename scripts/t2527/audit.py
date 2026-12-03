from pathlib import Path
import sys,json,hashlib,subprocess,re,struct,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2527-fixed720-isa';O.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t2422'));from elf import inspect
obj=R/'out/t2520-fixed720/lift_overlay.o'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
d=inspect(obj);put('object-structure.json',d);print('overlay words',d['raw_executable_words'],'relocations',d['relocation_count'],flush=True)
auditor=R/'out/133-savedata-names-isa/audit.py'
assert sha(auditor)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
subprocess.run([sys.executable,str(auditor),str(obj),str(O/'overlay-isa.json')],check=True)
a=json.loads((O/'overlay-isa.json').read_text());assert not a['prohibited'] and not a['observed_sme_sve'] and not d['raw_forbidden_hits'];assert a['decoded_words']==d['raw_executable_words'];print('PASS overlay object scan',a['decoded_words'],flush=True)
C=R/'out/t2520-fixed720';S=C;V=json.loads((C/'identity.json').read_text());before={n:sha(S/n) for n in V['artifacts']};assert before==V['artifacts']
assert before['switch-nx2.elf']=='c0ac63fc7916dd67136d7a9c3bb263b95bce70a7d5e727b32aeacd1865d2f544'
assert before['F4-fixed720-ME1.nro']=='0abfe07542dc168fe1a39824c4e447ebd52c7a13e9d892aa66afab5981fe7d58'
assert sha(obj)=='2ebb3e2636e98363a30a2581936505ae5eee19ccea61a1ade125665933d659d3'
f4=json.loads((R/'out/t2440-f4-final-isa/receipt.json').read_text());assert f4['status']=='PASS_FINAL_ISA_BINDING';assert sha(R/'out/t2440-f4-final-isa/receipt.json')==json.loads((W/'metadata/tasks/T2440/receipt.json').read_text())['receipt_sha256']
old=R/'out/t2309-f3/lift_overlay.o';new=obj
base=json.loads((R/'out/t2438-f4-switch/identity.json').read_text())['selected']['switch'];selected=V['selected']['switch'];expected=dict(base);del expected[str(old)];expected[str(new)]=sha(new);assert expected==selected
for p,h in selected.items():assert sha(p)==h,p
put('inherited-inputs.json',dict(reference='T2440',receipt_sha256=sha(R/'out/t2440-f4-final-isa/receipt.json'),preserved_inputs=[dict(path=p,sha256=h) for p,h in base.items() if p!=str(old)],changed_object=str(new),changed_object_sha256=sha(new)))
# Final LOAD set: all system and game inputs remain those certified by F4, except archive replacement.
oldloads=json.loads((R/'out/t2440-f4-final-isa/input-delta.json').read_text())['inputs'];oldpaths={x['path']:x['sha256'] for x in oldloads};expectloads=dict(oldpaths);del expectloads[str(old)];expectloads[str(new)]=sha(new)
lines=(S/'switch.map').read_text().splitlines();loads={x[5:].strip() for x in lines if x.startswith('LOAD ') and x[5:].strip()!='linker stubs'};assert loads==set(expectloads),(loads-set(expectloads),set(expectloads)-loads)
for p,h in expectloads.items():assert sha(p)==h,p
# Reuse ELF reader, segment/NRO/patch binding, TLS helper and guarded-libgcc checks.
sys.modules.pop('elf',None);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read as readelf
b,secs,syms,ph=readelf(S/'switch-nx2.elf');raw,os,_,_=readelf(obj)
owner=str(new);start=next(i for i,l in enumerate(lines) if 'Linker script and memory map' in l);section='';kept={};dropped=set();stub=[]
for i,line in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',line)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',line)
 if not m:continue
 addr,z,o=int(m[1],16),int(m[2],16),m[3]
 if o==owner and z:
  if i<start:dropped.add(section)
  elif section in os:
   assert section not in kept,(section,kept.get(section));kept[section]=(addr,z)
 if i>=start and z and (o=='linker stubs' or ('veneer' in o.lower() and not o.endswith('.o'))):stub.append(dict(section=section,address=addr,bytes=z,owner=o))
assert not stub,stub
linked=bytearray(raw);spans=[]
for n,s in os.items():
 if not s[2]&4 or not s[5]:continue
 assert n in kept or n in dropped,n
 if n not in kept:continue
 addr,z=kept[n];assert z==s[5]
 p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);value=b[p[2]+addr-p[3]:p[2]+addr-p[3]+z];assert len(value)==z
 linked[s[4]:s[4]+z]=value;spans.append(dict(section=n,address=hex(addr),bytes=z))
finalobj=O/'overlay-linked-bytes.o';finalobj.write_bytes(linked)
subprocess.run([sys.executable,str(auditor),str(finalobj),str(O/'overlay-linked-isa.json')],check=True)
la=json.loads((O/'overlay-linked-isa.json').read_text());assert not la['prohibited'] and not la['observed_sme_sve'];assert la['decoded_words']==d['raw_executable_words'];li=inspect(finalobj);assert not li['raw_forbidden_hits']
put('overlay-final-binding.json',dict(original_object_sha256=sha(obj),linked_instruction_object_sha256=sha(finalobj),map_owner=owner,executable_spans=spans,discarded_executable_sections=sorted({n for n,s in os.items() if s[2]&4 and s[5]}-set(kept)),new_veneers=stub,scope='Every retained overlay executable section replaced with exact final ELF LOAD bytes before ISA disassembly, including resolved/relaxed instructions. Discarded sections retain separately audited input bytes. Relocation target correctness is not a semantic review.'))
c=dict(root=str(R),output=str(O),elf=str(S/'switch-nx2.elf'),raw_elf=str(S/'switch.elf'),nro=str(S/'F4-fixed720-ME1.nro'),map=str(S/'switch.map'),verification=str(O/'verification-adapter.json'))
assert 'RESULT: PASS' in (C/'check_nro.log').read_text()
put('verification-adapter.json',dict(check_nro='PASS_STRUCTURAL',source=str(C/'identity.json'),source_sha256=sha(C/'identity.json'),artifacts={n:dict(sha256=h) for n,h in before.items()}));put('config.json',c)
subprocess.run([sys.executable,str(W/'scripts/t2440/tls.py'),'--elf',c['elf'],'--map',c['map'],'--output',str(O/'dispatch-tls.json')],check=True)
subprocess.run([sys.executable,str(W/'scripts/t2437/guards.py'),'--config',str(O/'config.json')],check=True)
tail=(W/'scripts/t2041/binding_tail.py').read_text().replace("(O/'F1-runtime-ME1.nro')","Path(c['nro'])").replace("(O/'F1-runtime-ME1.elf')","Path(c['raw_elf'])")
exec(tail,dict(Path=Path,struct=struct,R=R,O=S,E=O,b=b,secs=secs,syms=syms,ph=ph,put=put,sha=sha,c=c))
assert before=={n:sha(S/n) for n in before}
for p,h in expectloads.items():assert sha(p)==h
put('receipt.json',dict(task='T2527',status='PASS_INCREMENTAL_ISA_ONLY',candidate=before,object_sha256=sha(obj),inherited_LOAD_inputs=len(expectloads)-1,preserved_selected_inputs=len(base)-1,raw_overlay_words=a['decoded_words'],linked_overlay_words=la['decoded_words'],linked_spans=len(spans),linked_overlay_bytes=sum(x['bytes'] for x in spans),forbidden=0,observed_sme_sve=0,new_veneers=0,evidence={p.name:sha(p) for p in O.glob('*.json') if p.name!='receipt.json'},limits=['ISA only; no repeated correctness review','No QEMU/Thor/physical/performance acceptance','Inherited instructions reuse exact F4 input hashes; known F4 guarded libgcc exclusions preserved','Final overlay instruction scan covers linker relaxation; not relocation target semantic review'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS incremental final ISA; receipt',O/'receipt.json',flush=True)
