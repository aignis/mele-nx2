"""Close bounded object delivery; final-layout and platform gates deliberately open."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil,struct
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/packed-cache-asm';I=R/'out/night-20261201/I02-quota-native';M=R/'out/night-20261201/packed-cache-model'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def put(p,j):p.write_text(json.dumps(j,indent=2)+'\n')
def rec(p):return dict(path=str(p).replace(str(R)+'/', ''),sha256=sha(p),bytes=p.stat().st_size)
# Machine code/storage verification, including all OFF allocated sections and text relocations.
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
p,ps,py,pp=ns['read'](R/'out/night-20261201/quota-native/bare_dispatch_guest.o');f,fs,fy,fp=ns['read'](O/'OFF.o');b,ss,sy,ph=ns['read'](O/'ON.o')
for n,sec in ps.items():
 if sec[2]&2:
  x=fs[n];assert x[1:4]==sec[1:4] and x[5:]==sec[5:],n
  if sec[1]!=8:assert p[sec[4]:sec[4]+sec[5]]==f[x[4]:x[4]+x[5]],n
# Relocations carry symbol indices, so compare readelf semantic lines instead.
tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf'
for mode,path in [('parent',R/'out/night-20261201/quota-native/bare_dispatch_guest.o'),('OFF',O/'OFF.o'),('ON',O/'ON.o')]:
 out=subprocess.check_output([tool,'-rW',str(path)],text=True);(O/(mode+'-relocs.txt')).write_text(out)
parent=(O/'parent-relocs.txt').read_text().split("Relocation section '.rela.text'")[1].split('Relocation section')[0]
off=(O/'OFF-relocs.txt').read_text().split("Relocation section '.rela.text'")[1].split('Relocation section')[0]
assert parent.split('entries:\n')[1]==off.split('entries:\n')[1]
packed=sy['recomp_indirect_packed_cache'];old=sy['recomp_indirect_cache'];assert packed[4]==32768 and packed[3]%64==0 and packed[1]&3==2 and ss['.bss'][8]>=64
assert old[4]==131072 and old[3]+old[4]<=packed[3]
dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(O/'ON.o')],text=True);(O/'ON-disassembly.txt').write_text(dis)
# Payload access instructions established in committed source; no exported payload pointer or C accessor.
s=(H/'candidate.S').read_text();assert s.count('    ldr x2,[x17]')==1 and s.count('    str x6,[x4]')==1
model=[]
for name in ['atomic64.log','aba_reentry.log','prepublication.log','herd64-research/split_store64-auto.log','herd64-research/split_read64-auto.log']:
 path=M/'fixed64'/name
 if not path.exists():
  # Inspect exact existing names; never manufacture a successful result.
  matches=list((M/'fixed64/herd64-research').glob(Path(name).stem.replace('-auto','')+'*log'));matches=[x for x in matches if 'Observation ' in x.read_text()];assert matches,name;path=matches[0]
 txt=path.read_text();obs=[line for line in txt.splitlines() if line.startswith('Observation ')];assert obs and 'Warning:' not in txt and 'Fatal' not in txt,(path,obs)
 if 'split_' in path.name:assert any('Sometimes' in x for x in obs)
 model.append(dict(artifact=rec(path),observations=obs,reused=True))
put(O/'static-object.json',dict(status='PASS_OBJECT_ONLY',OFF_allocated_sections_identical=True,OFF_text_relocations_identical=True,storage=dict(bytes=packed[4],offset=packed[3],alignment=ss['.bss'][8],hidden=True,old_distinct=True),source_payload_accesses='one LDR X reader and one STR X writer macro; no direct C consumers or resets; old barrier branch retained',model=model,final_elf_not_examined=True))
frozen=read(I/'frozen-inputs.json');after=[];changed=[]
for x in frozen:
 path=Path(x['path']) if x['path'].startswith('/') else R/x['path'];assert sha(path)==x['sha256'],path
 y=dict(x)
 if path.name=='bare_dispatch_guest.o':changed.append(x);y=rec(O/'ON.o')
 after.append(y)
assert len(frozen)==546 and len(changed)==1
put(O/'frozen-inputs.json',after)
recipe=read(O/'compose-recipe.json');receipt=read(O/'ON.receipt.json');assert receipt['object']['sha256']==sha(O/'ON.o')
recipe.update(status='OBJECTS_READY_QEMU_BOUNDED_FINAL_GATES_OPEN',objects_ready=True,delivery_classification='PARTIAL_DIAGNOSTIC',global_pass=False,parent=dict(path='out/night-20261201/I02-quota-native/verification.json',sha256=sha(I/'verification.json')),substitution=[dict(name='bare_dispatch_guest.o',before=changed[0],after=rec(O/'ON.o'),receipt=rec(O/'ON.receipt.json'))],unchanged_inputs=545,research_recipe=rec(R/'out/night-20261201/indirect-packed-cache-recipe.json'),access_inventory=rec(M/'access-inventory.json'),hardware_scope=rec(M/'fixed64/hardware-scope.json'),quota='I02 native bypass and cooperative decrement preserved inside changed object',source_commit=receipt['sources'][0]['commit'],frozen_inputs=rec(O/'frozen-inputs.json'),activation='compile with LIFT_INDIRECT_PACKED_CACHE=1; source default0; no runtime toggle or reset',evidence={x:sha(O/x) for x in ['bank-results.json','resolver-results.json','static-object.json','ON.isa.json','OFF.isa.json','OFF.receipt.json','split-witness.json']},remaining_gates=recipe['final_elf_gates'],limits=recipe['limits']+['No final ELF/NRO linked or uploaded; no physical performance claim','Inherited545 inputs only conserved by hash, no complete source-object provenance','No C11/sanitizer64 claim because payload is ASM-only','Final constructor/lifetime/Normal coherent mapping certification required before delivery; parent static inventory is partial'],disk=dict(utc=str(datetime.datetime.now(datetime.timezone.utc)),C_free=shutil.disk_usage('/mnt/c').free,V_free=shutil.disk_usage('/mnt/v').free))
put(O/'compose-recipe.json',recipe)
for path in H.iterdir():
 if path.is_file():shutil.copy2(path,O/path.name)
print('READY',sha(O/'ON.o'),'inherited',len(frozen)-1,'models',len(model))
