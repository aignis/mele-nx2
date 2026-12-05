"""Summarize observed control stages without inferring a functional pass."""
import json,hashlib
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3496'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
pre=json.loads((O/'preflight.json').read_text());result=json.loads((O/'result.json').read_text());lines=(O/'qemu.log').read_text(errors='replace').splitlines()
# Resource tree is unmounted after execution; source hashes already verified through read-only binding.
originals=[]
for c in pre['checks']:
 p=Path(c['path'].replace('/mnt/v/','V:/'))
 if '/out/t3489/sdmc/' in c['path']:continue
 actual=sha(p);assert actual==c['sha256'];originals.append(dict(path=str(p),sha256=actual,unchanged=True))
markers=['LIFT_IMAGE','LIFT_ARENA','RV_FRAME','RUN_END','TELEMETRY_ERROR','arena','guest_image','vk_instance']
observed={m:[dict(line=i+1,text=l) for i,l in enumerate(lines) if m in l][:12] for m in markers}
result.update(originals_unchanged=originals,milestones=observed,first_explicit_point=next((dict(line=i+1,text=l) for i,l in enumerate(lines) if 'LIFT_IMAGE' in l or 'LIFT_ARENA' in l),None),claim='OBSERVED_ONLY_NO_FUNCTIONAL_OR_GRAPHICS_PASS')
(O/'verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(rc=result['rc'],first=result['first_explicit_point'],markers={k:len(v) for k,v in observed.items()})))
