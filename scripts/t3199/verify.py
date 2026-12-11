"""Verify actual RangePreparation call argument and run existing input ISA auditor."""
import json,subprocess,re,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3199';v=json.loads((O/'verification.json').read_text());obj=Path(v['object'])
text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(obj)],text=True);lines=text.splitlines();proof=[]
for i,l in enumerate(lines):
 if 'R_AARCH64_CALL26' in l and 'r0x_push' in l:
  near='\n'.join(lines[max(0,i-8):i+1])
  if re.search(r'mov\s+w0, #0x10\s',near):proof.append(near)
assert proof,'RangePreparation kind16 call absent'
audit=R/'out/133-savedata-names-isa/audit.py';assert hashlib.sha256(audit.read_bytes()).hexdigest()=='0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c'
p=subprocess.run(['python3',str(audit),str(obj),str(O/'object-isa.json')],capture_output=True,text=True);(O/'object-isa.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
v.update(status='PASS_COMBINED_OBJECT_LAYOUT952_RANGE_KIND16_INPUT_ISA',range_preparation_object_disassembly=proof,object_isa_report=str(O/'object-isa.json'),T3196_adapter_pending=True)
(O/'verification.json').write_text(json.dumps(v,indent=2)+'\n');print(v['status'])
