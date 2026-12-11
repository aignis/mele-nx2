"""Incremental ISA audit on new inputs and their final relocated executable bytes."""
from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2745';I=O/'isa';I.mkdir(exist_ok=True);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
summary=[]
for candidate,names in [('t2715',[R/'out/t2715/main.o',R/'out/t2715/drv0.o']),('t2731',[R/'out/t2731/main.o',R/'out/t2731/drv0.o']),('calibration',[O/'runtime_lift.o',O/'lift_hle_io.o',O/'lift_overlay.o',R/'out/t2734/lift_calibration.o',R/'out/t2734/lift_calibration_switch.o']),('t2736',[R/'out/t2736/backend.cpp.o',R/'out/t2736/src__video_core__amdgpu__liverpool.cpp.o',R/'out/t2736/r0v3_capture.o'])]:
 if len(sys.argv)>1 and candidate not in sys.argv[1:]:continue
 D=O/candidate;A=I/candidate;A.mkdir(exist_ok=True)
 assert (D/'verification.json').exists(),candidate+' not finished'
 elf,_,_,ph=read(D/'switch-nx2.elf');lines=(D/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
 for i,l in enumerate(lines):
  m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
  if m:section=m[1]
  m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
  if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
 rows=[]
 for obj in names:
  key=str(obj)
  if candidate=='t2736':
   archive=D/'libvideocore-t2736.a';member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(archive),obj.name]);assert hashlib.sha256(member).hexdigest()==sha(obj);key=str(archive)+'('+obj.name+')'
  raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
  for name,s in ss.items():
   if not s[2]&4 or not s[5]or (key,name)not in kept:continue
   addr,z=kept[(key,name)];assert z==s[5],(key,name,z,s[5]);p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
  assert spans,key
  linked=A/(obj.name+'-linked.o');linked.write_bytes(patched)
  for file,label in [(obj,'input'),(linked,'linked')]:
   out=A/(obj.name+'-'+label+'.json');p=subprocess.run(['python3',str(audit),str(file),str(out)],capture_output=True,text=True);(A/(obj.name+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(file,p.stderr);result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve'],file
  rows.append(dict(object=key,sha256=sha(obj),linked_sha256=sha(linked),spans=spans));print(candidate,'PASS',obj.name,len(spans),flush=True)
 identity=json.loads((D/'identity.json').read_text());loads={l[5:].strip()for l in lines if l.startswith('LOAD ')}
 for p,h in identity['selected'].items():
  assert sha(p)==h,p
  if Path(p).suffix in ('.o','.a'):assert p in loads,p
 veneers=[l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()];assert veneers==['LOAD linker stubs'],veneers
 receipt=dict(task='T2745',candidate=candidate,status='PASS_INCREMENTAL_INPUT_AND_LINKED',objects=rows,changed_objects=len(names),selected_hashes_and_loads_verified=True,forbidden=0,sme_sve=0,new_veneers=0,artifacts=json.loads((D/'verification.json').read_text())['artifacts'],limits='Changed objects and final relocated executable sections only; inherited code not re-audited. No physical correctness or full provenance claim.')
 (A/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');summary.append(dict(candidate=candidate,receipt=str(A/'receipt.json'),sha256=sha(A/'receipt.json'),status=receipt['status']))
(I/'receipt.json').write_text(json.dumps(dict(task='T2745',status='PASS_INCREMENTAL_INPUT_AND_LINKED',candidates=summary,auditor_sha256=sha(audit)),indent=2)+'\n');print('ISA PASS',flush=True)
