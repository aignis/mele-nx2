"""T1557: derive report identity from immutable artifacts; --apply changes reports only."""
from pathlib import Path
import hashlib,json,struct,subprocess,shutil,sys
O=Path('/mnt/v/masseffect/me1-sw2/out/130-bounded-dispatch-prepared');A=O.parent/'130-bounded-dispatch-isa';R=Path('/home/icasula/e2-t1557-buildid');D=Path(__file__).resolve().parent;P=O.parent/'130-partial-stop';EXPECTED='a899381923733511884483c28817281430410b279fb2a4d445c0e27af2373ff7';T='130-bounded-dispatch-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n')
def elf_id(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n,idx=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];st=ss[idx];strings=b[st[4]:st[4]+st[5]]
 for s in ss:
  name=strings[s[0]:strings.index(0,s[0])].decode()
  if name!='.note.gnu.build-id':continue
  no,sz,kind=struct.unpack_from('<III',b,s[4]);start=s[4]+12;assert kind==3 and b[start:start+no].rstrip(b'\0')==b'GNU';at=start+(no+3)//4*4;return b[at:at+sz]
 raise ValueError('GNU build-id note missing')
def manifest(root):
 return {n.lstrip('*'):h for line in (root/'SHA256SUMS').read_text().splitlines() for h,n in [line.split(None,1)]}
def update_manifest(root):
 files=sorted(p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS');(root/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(root)}\n' for p in files))
raw=(O/(T+'.nro')).read_bytes();assert raw[0x10:0x14]==b'NRO0';assert sha(O/(T+'.nro'))==EXPECTED
header=raw[0x40:0x60];actual=header[:16].hex();note=elf_id(O/(T+'-nx2.elf'));original_note=elf_id(O/(T+'.elf'));assert note==original_note and note[:16]==header[:16] and header==note.ljust(32,b'\0');assert any(header[:16])
base=O.parent/'127-jumptable-corpus-prepared';base_id=(base/'127-jumptable-corpus-ME1.nro').read_bytes()[0x40:0x50].hex();assert actual!=base_id
ident=read(O/'identity-effective.json');previous=ident['build_id'];assert previous in (base_id,actual)
source=P/'source/runtime/switch/source/lift_nro_io.c';assert sha(source)==read(P/'receipt.json')['source_hashes']['runtime/switch/source/lift_nro_io.c']
assert read(O/'selected-inputs.json')['runtime']['lift_nro_io.o']==sha(P/'binary/lift_nro_io.o')
s=source.read_text();assert 'base[0x40 + i]' in s and 'i < 16' in s and 'char build_id[33]; lift_final_build_id(build_id);' in s and 'lift_session_reserve("sdmc:/me1/runs",build_id' in s
session=P/'source/runtime/switch/source/lift_session.c';assert 'strcpy(session_build,build)' in session.read_text().replace(' ','')
dis_path=D/'runtime-id.dis' if (D/'runtime-id.dis').exists() else D/'runtime-build-id.dis';dis=dis_path.read_text();assert '<lift_log_open_sd>:' in dis and 'add\tx3, x3, #0x40' in dis and '<lift_session_reserve>' in dis
artifacts={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file() and p.suffix in {'.nro','.elf','.map','.o','.a'}}
proof=dict(task='T1557 (identidad de runs)',status='PASS_REPORT_ONLY_CORRECTION',nro_sha256=EXPECTED,composition_commit=ident['composition_commit'],effective_session_build_id=actual,gnu_build_id=note.hex(),nro_header_build_id_32=header.hex(),nro_header_byte_range='0x40..0x4f inclusive (first 16 of 32 ID bytes)',base127_session_build_id=base_id,previous_report_build_id=previous,cause='compose.py copied base identity dict and omitted build_id override; ISA result copied identity-effective.json field',source=dict(path=str(source),sha256=sha(source),function='lift_final_build_id, inlined into lift_log_open_sd; _start+0x40, 16 bytes, lowercase hex; passed to lift_session_reserve',session_path=str(session),session_sha256=sha(session),session_behavior='reserve root/build/run and copy supplied 32 hex characters into session_build'),linked_disassembly_sha256=sha(dis_path),run_parent='sdmc:/me1/runs/'+actual,immutable_artifacts=artifacts,binary_modified=False,recompiled=False,physical_validation=False)
if '--apply' not in sys.argv:
 print(json.dumps({k:v for k,v in proof.items() if k!='immutable_artifacts'},indent=2));sys.exit(0)
backup=A/'identity-amendment';backup.mkdir(exist_ok=True)
assert not (backup/'amendment.json').exists(),'already applied; do not overwrite original evidence'
old_manifest=manifest(O)
for n,h in old_manifest.items():assert sha(O/n)==h,n
for root,names in [(O,['identity-effective.json','receipt.json','preparation.json','SHA256SUMS','RECIPE.txt','compose.py','finalize.py']),(A,['result.json','input-manifest.json','SHA256SUMS'])]:
 sub=backup/('candidate-before' if root==O else 'isa-before');sub.mkdir(exist_ok=True)
 for n in names:shutil.copy2(root/n,sub/n)
proof['amendment_commit']=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
shutil.copy2(dis_path,O/'runtime-build-id.dis');shutil.copy2(Path(__file__),O/'build-identity.py')
dump(O/'build-id-proof.json',proof)
ident['build_id']=actual;ident['build_id_source']=dict(proof='build-id-proof.json',kind='NRO header first 16 GNU build-ID bytes',nro_sha256=EXPECTED,gnu_build_id=note.hex());dump(O/'identity-effective.json',ident)
receipt=read(O/'receipt.json');receipt.update(build_id=actual,build_id_source=ident['build_id_source'],identity_sha256=sha(O/'identity-effective.json'));dump(O/'receipt.json',receipt)
prep=read(O/'preparation.json');prep['final_identity_sha256']=sha(O/'identity-effective.json');dump(O/'preparation.json',prep)
for n in ('compose.py','finalize.py'):shutil.copy2(R/'scripts/t1554'/n,O/n)
with (O/'RECIPE.txt').open('a') as f:f.write('\nT1557 report-only correction: effective session ID '+actual+' derives from final NRO header bytes 0x40..0x4f, GNU note '+note.hex()+'. NRO SHA256 '+EXPECTED+'. lift_log_open_sd reads this ID and passes it to lift_session_reserve; runs use sdmc:/me1/runs/'+actual+'/<run>. The former 127 ID existed only in copied JSON reports. No NRO/ELF/map/object bytes changed. Exact source, linked disassembly and hashes are in build-id-proof.json/runtime-build-id.dis; reproduce with build-identity.py (read-only default). Original audit snapshots are retained in the ISA identity-amendment directory.\n')
for n,h in artifacts.items():assert sha(O/n)==h,n
update_manifest(O)
changed={n:dict(before=h,after=sha(O/n)) for n,h in old_manifest.items() if sha(O/n)!=h}
allowed={'identity-effective.json','receipt.json','preparation.json','compose.py','finalize.py','RECIPE.txt'};assert set(changed)<=allowed
proof.update(changed_existing_reports=changed,added_report_files=sorted(set(manifest(O))-set(old_manifest)),original_candidate_manifest_sha256=sha(backup/'candidate-before/SHA256SUMS'),current_candidate_manifest_sha256=sha(O/'SHA256SUMS'),artifact_hashes_before_after_equal=True)
dump(backup/'amendment.json',proof)
audit=read(A/'result.json');assert audit['binding']['nro_sha256']==EXPECTED;assert audit['build']==base_id
audit['build']=actual;audit['report_identity_amendment']=dict(task='T1557 (identidad de runs)',evidence='identity-amendment/amendment.json',binary_modified=False,original_audit_snapshot_preserved=True,current_candidate_manifest_sha256=sha(O/'SHA256SUMS'));dump(A/'result.json',audit)
input_manifest=read(A/'input-manifest.json');input_manifest['post_audit_report_amendment']=audit['report_identity_amendment'];dump(A/'input-manifest.json',input_manifest)
with (A/'RECIPE.txt').open('a') as f:f.write('\nT1557: build report corrected from inherited 127 ID to actual session ID '+actual+'. ISA payload binding remains '+EXPECTED+'; original audit snapshots and report-only deltas are in identity-amendment/. No rules, observations or exception status changed.\n')
update_manifest(A)
print('REPORT ID CORRECTED',actual,'NRO UNCHANGED',EXPECTED,'changed reports',sorted(changed))
