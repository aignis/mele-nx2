"""Incremental linked ISA gate. Run only after E2 supplies final artifacts and check_nro PASS.
python audit.py ELF MAP NRO CHECK_LOG INPUT_PROOFS.json [RESOLUTION.json]
INPUT_PROOFS: {object_sha256: {report: path, report_sha256: hash}}.
Reports must be accredited input ISA results. Missing proofs stop the audit; never rescan inputs silently.
"""
from pathlib import Path
import sys,json,subprocess,re,hashlib
from compare import compare,sha
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
AUDITOR=R/'out/133-savedata-names-isa/audit.py'
def audit(elf,mapfile,nro,check,proofs,resolution=None,out=None):
 out=out or R/('out/t3210-self'if elf==R/'out/t2643/switch-nx2.elf'else 'out/t3210');out.mkdir(parents=True,exist_ok=True)
 artifacts={k:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for k,p in dict(elf=elf,map=mapfile,nro=nro,check_nro=check).items()}
 assert 'RESULT: PASS' in check.read_text(),'E2 check_nro PASS missing'
 assert sha(AUDITOR)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
 control=json.loads((R/'out/t2643/receipt.json').read_text());assert control['isa']['status']=='PASS_INCREMENTAL_TWO_OBJECTS_INPUT_AND_LINKED'
 delta=compare(mapfile,resolution);(out/'delta.json').write_text(json.dumps(delta,indent=2))
 # Unknown contributed inputs must not disappear behind an empty delta.
 assert not delta['unmapped_changed'],delta['unmapped_changed']
 text=mapfile.read_text();stubs=[l.strip()for l in text.splitlines()if 'linker stubs' in l or 'veneer' in l.lower()];assert stubs==['LOAD linker stubs'],stubs
 binary,_,_,ph=read(elf);scratch=Path('/tmp/me1-build/t3210');scratch.mkdir(parents=True,exist_ok=True);results=[]
 for index,item in enumerate(delta['changed']):
  logical=item['input'];physical=Path(item['physical']);prefix=logical+'('
  spans=[r for r in delta['relocated_contributions']if r['input']==logical or r['input'].startswith(prefix)]
  members=sorted({r['input']for r in spans});archive=physical.read_bytes()[:8]==b'!<arch>\n'
  for mi,member in enumerate(members):
   source=physical
   if archive:
    assert member.startswith(prefix) and member.endswith(')'),member
    member_name=member[len(prefix):-1];source=scratch/f'{index}-{mi}-input.o'
    data=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(physical),member_name]);assert data;source.write_bytes(data)
   h=sha(source);proof=proofs.get(h);assert proof,('missing accredited input ISA proof',member,h)
   report=Path(proof['report']);assert sha(report)==proof['report_sha256'];input_result=json.loads(report.read_text());assert not input_result['prohibited']and not input_result['observed_sme_sve']
   raw,sections,_,_=read(source);patched=bytearray(raw);used=[]
   for span in spans:
    if span['input']!=member:continue
    section=sections.get(span['section'])
    if not section or not section[2]&4:continue
    address,size=span['address'],span['bytes'];assert size==section[5],(member,span)
    segment=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=address and address+size<=p[3]+p[5])
    data=binary[segment[2]+address-segment[3]:segment[2]+address-segment[3]+size];assert len(data)==size
    patched[section[4]:section[4]+size]=data;used.append(span)
   if not used:
    assert not any(r['section'].startswith(('.text','.init','.fini'))for r in spans if r['input']==member),('unresolved executable contribution',member)
    results.append(dict(input=member,input_sha256=h,executable_bytes=0,input_proof=proof));continue
   linked=scratch/f'{index}-{mi}-linked.o';linked.write_bytes(patched);dest=out/f'{index}-{mi}-linked-isa.json'
   p=subprocess.run(['python3',str(AUDITOR),str(linked),str(dest)],capture_output=True,text=True);(out/f'{index}-{mi}.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
   result=json.loads(dest.read_text());assert not result['prohibited']and not result['observed_sme_sve']
   results.append(dict(input=member,input_sha256=h,input_proof=proof,linked_object_sha256=sha(linked),linked_report=str(dest),linked_report_sha256=sha(dest),spans=used))
 assert all(sha(Path(v['path']))==v['sha256']for v in artifacts.values()),'artifact changed during audit'
 verdict=dict(task='T3210',status='PASS_INCREMENTAL_LINKED_ISA',artifacts=artifacts,control_receipt_sha256=sha(R/'out/t2643/receipt.json'),comparator_sha256=sha(Path(__file__).with_name('compare.py')),delta_sha256=sha(out/'delta.json'),contributions=results,changed_inputs=len(delta['changed']),removed_inputs=delta['removed'],limitations=['Reuses accredited input proofs by exact object hash; unchanged inputs inherited from T2643 census, not rescanned.','NRO identity bound to ELF/map/check log supplied by E2; packaging provenance and functional review remain separate gates.','No physical performance claim.'])
 (out/'verdict.json').write_text(json.dumps(verdict,indent=2));return verdict
if __name__=='__main__':
 elf,mapfile,nro,check=map(Path,sys.argv[1:5]);proofs=json.loads(Path(sys.argv[5]).read_text());resolution=json.loads(Path(sys.argv[6]).read_text())if len(sys.argv)>6 else None
 print(audit(elf,mapfile,nro,check,proofs,resolution)['status'])
