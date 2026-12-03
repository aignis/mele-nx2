from pathlib import Path
import sys,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2643';I=O/'isa';I.mkdir(exist_ok=True);sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c';elf,_,_,ph=read(O/'switch-nx2.elf');lines=(O/'switch.map').read_text().splitlines();start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l);kept={};section=''
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
rows=[]
for n in ['sw_libc_shims','sw_libm_shims']:
 obj=O/(n+'.o');raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[]
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or (str(obj),name)not in kept:continue
  addr,z=kept[(str(obj),name)];assert z==s[5];p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,n
 linked=I/(n+'-linked.o');linked.write_bytes(patched)
 for file,label in [(obj,'input'),(linked,'linked')]:
  out=I/(n+'-'+label+'.json');p=subprocess.run(['python3',str(audit),str(file),str(out)],capture_output=True,text=True);(I/(n+'-'+label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0;result=json.loads(out.read_text());assert not result['prohibited']and not result['observed_sme_sve']
 rows.append(dict(object=str(obj),sha256=sha(obj),linked_sha256=sha(linked),spans=spans))
# Full exact retained input census is the incremental boundary against accepted F4-V1.
identity=json.loads((O/'identity.json').read_text());selected=identity['selected']['switch'];loads={l[5:].strip()for l in lines if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'};baseline_lines=(R/'out/t2610-v1/switch.map').read_text().splitlines();expected={l[5:].strip()for l in baseline_lines if l.startswith('LOAD ')and l[5:].strip()!='linker stubs'}
for old,new in identity['replacements'].items():expected.remove(old);expected.add(new)
assert loads==expected,(loads-expected,expected-loads)
accepted={x['path']:x['sha256']for x in json.loads((R/'out/t2440-f4-final-isa/input-delta.json').read_text())['inputs']}
implicit={p:sha(p)for p in loads-set(selected)}
for p,h in implicit.items():assert accepted[p]==h,p
(I/'implicit-inputs.json').write_text(json.dumps(implicit,indent=2))
for p,h in selected.items():assert sha(p)==h
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(O/'switch-nx2.elf')],text=True)
for symbol in ['me1_math_resolve','me1_math_dispatch_op','hle_resolve_route','hle_dispatch_route']:assert sum(l.endswith(' '+symbol)for l in nm.splitlines())==1,symbol
object_nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(O/'sw_libm_shims.o')],text=True);assert ' me1_math_dispatch_frame' in object_nm
assert [l.strip()for l in lines if 'linker stubs' in l or 'veneer' in l.lower()]==['LOAD linker stubs']
artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['F4-V1-T2592-ME1.nro','switch.elf','switch-nx2.elf','switch.map']}
r=dict(task='T2643',status='LOCAL_GATES_PASS_REVIEW_PENDING',commit=identity['commit'],artifacts=artifacts,isa=dict(status='PASS_INCREMENTAL_TWO_OBJECTS_INPUT_AND_LINKED',objects=rows,retained_inputs=len(selected)-2),gates=['Switch two-object compiler receipts','Switch platform normalization exact after reverting only two T2592 hunks','QEMU libm and cache OFF/ON banks','check_nro','incremental ISA inputs and relocated executable bytes; exact LOAD census'],identity_sha256=sha(O/'identity.json'),limitations=['Review pending; no FTP or physical measurement.','Inherited F4-V1 inputs conserved by hash, not newly accredited.','Physical comparison must use F4-V1 in the same light view and comparable clocks.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(status=r['status'],artifacts=artifacts),indent=2))
