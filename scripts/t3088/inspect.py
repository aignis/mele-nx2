"""Extract exact ELF strings and symbol evidence; no debug info dependency."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
elf=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
data=elf.read_bytes()
strings=[s.decode('ascii') for s in re.findall(rb'[\x20-\x7e]{16,}',data)]
selected=[s for s in strings if 'SAMPLER seq=' in s or '\"ticket_wait_ns\"' in s or 'PROFILE valid=%d frames=' in s]
assert len(selected)>=4
assert not any('present_bridge_valid=' in s for s in strings)
(out/'elf-formats.json').write_text(json.dumps(dict(elf=str(elf),sha256=hashlib.sha256(data).hexdigest(),formats=selected,recorded_present_bridge=False),indent=2)+'\n')
symbols=subprocess.check_output(['readelf','-Ws',str(elf)],text=True)
(out/'elf-symbols.txt').write_text('\n'.join(l for l in symbols.splitlines() if any(k in l for k in ('lift_profile_sample','lift_vc_present','lift_vc_profile_snapshot','T3059')))+'\n')
print('PASS ELF formats extracted; SAMPLER/PROFILE/trace contain no recorded bridge')
