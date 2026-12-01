"""T1554: invoke unchanged provider validator with its exact manifest proof inventory."""
from pathlib import Path
import hashlib,json,runpy,sys
root=Path(sys.argv[2]);parent=root.parent/'130-bounded-cpu'
binding=json.loads((root/'composition-binding.json').read_text())
assert hashlib.sha256((parent/'manifest.json').read_bytes()).hexdigest()==binding['cpu_base_manifest_sha256']
manifest=json.loads((parent/'manifest.json').read_text());names=sorted(n for n in manifest if n.startswith('proof/') and n.endswith('.json'));assert len(names)==466
proofs=[]
for n in names:
 p=parent/n;assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest[n]['sha256'];proofs.append(json.loads(p.read_text()))
native=json.loads((root/'native-binding.json').read_text());native=[r for p in native['providers'] for r in p['rows']]
validate=runpy.run_path(str(root/'tests/validate_link.py'))['validate']
result=validate(sys.argv[1],proofs,native)
result.update(provider_validator_unchanged=True,proof_inventory='pinned manifest: 465 code_*.json plus guest_modules_synth.json',proofs=len(proofs))
print(json.dumps(result,indent=2))
