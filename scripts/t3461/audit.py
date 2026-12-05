from pathlib import Path
import json,subprocess,hashlib,sys,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3461';O.mkdir(exist_ok=True);C=R/'out/t3457';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=json.loads((C/'review-isa-inputs.json').read_text());nro=Path(inputs['nro']['path']);assert sha(nro)==inputs['nro']['sha256']=='24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809'
assert sha(C/'link-selection.json')==inputs['selection_sha256'];assert sha(inputs['elf']['path'])==inputs['elf']['sha256']
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
d=json.loads((C/'link-selection.json').read_text());base=json.loads((R/'out/t3350/link-selection.json').read_text());archive=d['archive']['archive'];elf,_,_,ph=read(C/'switch-nx2.elf');lines=(C/'switch.map').read_text().splitlines();kept={};section='';start=next(i for i,l in enumerate(lines)if 'Linker script and memory map'in l)
for i,l in enumerate(lines):
 m=re.match(r'^ (\.[^\s]+)(?:\s|$)',l)
 if m:section=m[1]
 m=re.search(r'(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(.+?)\s*$',l)
 if m and i>=start and int(m[2],16)>0:kept[(m[3],section)]=(int(m[1],16),int(m[2],16))
def scan(p,n):
 out=O/(n+'.json');x=subprocess.run(['python3',str(audit),str(p),str(out)],capture_output=True,text=True);(O/(n+'.log')).write_text(x.stdout+x.stderr);return json.loads(out.read_text())
rows=[]
changed={x['member']for x in inputs['object_deltas']if x['bytes_changed']}
for row in d['objects']:
 if row['member']not in changed:continue
 obj=Path(row['path']);assert sha(obj)==row['sha256'];raw,ss,_,_=read(obj);patched=bytearray(raw);spans=[];key=str(obj)
 for name,s in ss.items():
  if not s[2]&4 or not s[5]or (key,name)not in kept:continue
  addr,z=kept[(key,name)];assert z==s[5];p=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=addr and addr+z<=p[3]+p[5]);patched[s[4]:s[4]+z]=elf[p[2]+addr-p[3]:p[2]+addr-p[3]+z];spans.append(dict(section=name,address=addr,bytes=z))
 assert spans,row['member']
 linked=O/(row['member']+'-linked.o');linked.write_bytes(patched)
 for p,label in [(obj,'input'),(linked,'linked')]:
  result=scan(p,row['member']+'-'+label);assert not result['prohibited']and not result['observed_sme_sve']
 rows.append(dict(member=row['member'],sha256=sha(obj),linked_sha256=sha(linked),spans=spans));print('PASS input/linked',row['member'],flush=True)
assert len(rows)==len(changed)==8
retained=[]
for p,h in d['selected']['switch'].items():
 assert sha(p)==h
 if p==archive:continue
 if Path(p).name in changed:continue
 assert base['selected']['switch'][p]==h;retained.append(dict(path=p,sha256=h))
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';old=base['archive']['archive'];members=subprocess.check_output([ar,'t',archive],text=True).splitlines();assert members==subprocess.check_output([ar,'t',old],text=True).splitlines();reuse=[]
for m in members:
 data=subprocess.check_output([ar,'p',archive,m]);prior=subprocess.check_output([ar,'p',old,m]);assert data==prior;reuse.append(dict(member=m,sha256=hashlib.sha256(data).hexdigest()))
full=scan(C/'switch-nx2.elf','full-final');prior=scan(R/'out/t3350/switch-nx2.elf','full-base')
def signature(xs):return sorted((f,re.sub(r'^\s*[0-9a-f]+:', '',l))for f,l in xs)
for key in ['prohibited','observed_sme_sve']:assert signature(full[key])==signature(prior[key]),key
assert not full['prohibited']
receipt=dict(task='T3461',status='PASS_INCREMENTAL_WITH_FULL_LINKED_BASE_COMPARISON',nro_sha256=sha(nro),elf_sha256=sha(C/'switch-nx2.elf'),selection_sha256=sha(C/'link-selection.json'),map_sha256=sha(C/'switch.map'),inputs_sha256=sha(C/'review-isa-inputs.json'),audit_sha256=sha(audit),changed=rows,retained_inputs=retained,retained_archive_members=reuse,base=dict(nro_sha256=sha(R/'out/t3350/T3350-JOINT-ME1.nro'),elf_sha256=sha(R/'out/t3350/switch-nx2.elf'),selection_sha256=sha(R/'out/t3350/link-selection.json'),full_scan=str(O/'full-base.json')),coverage='Full final/base scan closes prior ISA evidence gaps; inherited observations compared by function/opcode ignoring relocated addresses.',full_final_counts={k:len(full[k])for k in ['prohibited','observed_sme_sve']},functional_tests_repeated=False,binary_modified=False,runtime_backend_next_recipe=dict(runtime='scripts/t3444/qemu_startup.py at entrega/3454-qemu-startup; hosrun executes exact NRO with in-memory SVC/counter patches. Both prior candidate/control stop at six-core affinity; no renderer PASS.',backend='out/t3396/build_run.py reused by scripts/t3444/vulkan.py at entrega/3444-vulkan-native; native real Vulkan replay, controlled Linux environment. Requires bounded adaptation to final selection; not final NRO execution.',implemented=False))
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(receipt['status'],len(rows),len(reuse),receipt['full_final_counts'],flush=True)
