"""Incremental T3117 audit, using frozen T3027 final-image ISA baseline."""
from pathlib import Path
import json,hashlib,subprocess
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3117';I=R/'out/t3122';I.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=json.loads((R/'out/t3024/identity.json').read_text());current=json.loads((O/'identity.json').read_text());ref=json.loads((R/'out/t3027/receipt.json').read_text())
assert ref['status']=='PASS_FINAL_ISA_WITH_GUARDED_LIBGCC_EXCEPTIONS'
for name,h in ref['evidence'].items():assert sha(R/'out/t3027'/name)==h,name
for name,row in ref['artifacts'].items():assert sha(R/'out/t3024'/name)==row['sha256'],name
old=base['selected'];new=current['selected'];changed={'lift_calibration.o','lift_calibration_switch.o'};inherited=[]
for p,h in new.items():
 assert sha(p)==h,p
 if Path(p).name in changed:continue
 assert old.get(p)==h,p
 inherited.append(dict(path=p,sha256=h))
assert {p for p in old if p not in new}=={p for p in old if Path(p).name in changed}
(I/'inherited.json').write_text(json.dumps(dict(reference='out/t3027/receipt.json',reference_sha256=sha(R/'out/t3027/receipt.json'),count=len(inherited),inputs=inherited,scope='Identical selected input bytes; baseline ISA inherited, source-object provenance not accredited'),indent=2))
# Reuse established extraction of final relocated text into ELF object containers.
s=(W/'scripts/t2766/isa.py').read_text();start=s.index('elf,_,_,ph=read(');end=s.index('receipt=dict(')
s=s[start:end].replace("for row in producer['objects']:","for row in producer['objects']:").replace("obj=O/'inputs'/Path(row['object']).name;assert sha(obj)==row['sha256'];rec=obj.with_name(obj.stem+'.receipt.json');assert sha(rec)==row['receipt_sha256'];key=str(obj)","obj=Path(row['path']);assert sha(obj)==row['sha256'];rec=Path(row['receipt']);assert sha(rec)==row['receipt_sha256'];key=str(obj)")
import sys,re
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
identity=current;producer=json.loads((O/'objects.json').read_text());audit=R/'out/133-savedata-names-isa/audit.py';assert sha(audit)=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
exec(compile(s,'existing-incremental-auditor','exec'))
# Reproduce the exact canonical NRO from the audited final ELF using the selected converter and NACP.
B=Path('/tmp/me1-build/t3122');B.mkdir(parents=True,exist_ok=True);target=B/'reproduced.nro';converter='/opt/devkitpro/tools/bin/elf2nro';nacp=R/'out/t2643/F4.nacp'
cmd=[converter,str(O/'switch-nx2.elf'),str(target),'--nacp='+str(nacp)];p=subprocess.run(cmd,capture_output=True,text=True);(I/'elf2nro.log').write_text(p.stdout+p.stderr);assert p.returncode==0
nro=O/'T3117-calibration-pawn.nro';assert sha(target)==sha(nro)
(I/'elf-nro.json').write_text(json.dumps(dict(status='PASS_BYTE_IDENTICAL_REGENERATION',command=cmd,converter_sha256=sha(converter),nacp_sha256=sha(nacp),elf_sha256=sha(O/'switch-nx2.elf'),nro_sha256=sha(nro),reproduced_sha256=sha(target)),indent=2))
receipt=dict(task='T3122',status='PASS_INCREMENTAL_ISA',candidate='T3117',candidate_commit=current['commit'],NRO_sha256=sha(nro),objects=rows,inherited_inputs=len(inherited),forbidden=0,sme_sve_new_objects=0,new_veneers=0,auditor_sha256=sha(audit),artifacts={p.name:sha(p) for p in [O/'switch.elf',O/'switch-nx2.elf',O/'switch.map',nro]},evidence={p.name:sha(p) for p in I.iterdir() if p.is_file()},limits=['Inherited ISA from hash-verified T3024/T3027, including guarded libgcc SME exceptions; no new full final-image scan.','PARTIAL_DIAGNOSTIC source-object provenance inherited; only two new object compiler receipts.','Static ISA and ELF-to-NRO identity only; no physical correctness claim.'])
(I/'receipt.json').write_text(json.dumps(receipt,indent=2));print('PASS incremental ISA; inherited',len(inherited),'NRO',sha(nro),flush=True)
