"""Read-only summary of the fixed generation and inventory, independent of assembly."""
from pathlib import Path
import hashlib,json
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2249-f3-abi2';reports=[json.loads(p.read_text()) for p in (O/'emitted').glob('code_*/relift.json')]
assert len(reports)==465 and all(r['unsupported_references']==0 for r in reports)
g=json.loads((O/'generation.json').read_text());assert g['returncode']==0 and g['profiler'] is False
inv=json.loads((O/'inventory-resolution.json').read_text());assert inv['all_input_hashes_match'] and inv['object_count']==466
r=dict(task='T2249',status='GENERATION_PASS_ASSEMBLY_PENDING',generator_commit=g['generator_commit'],numbered_sources=465,synthetic_source='guest_modules_synth.s',total_sources=466,functions=sum(x['functions'] for x in reports),decoded_instructions=sum(x['instructions'] for x in reports),classified_instructionless_shims=sum(x['flag_neutral_saved_shims'] for x in reports),unsupported_references=0,profiler=False,context_symbol='_recomp_guest_context_v2',generation_manifest_sha256=hashlib.sha256((O/'generation.json').read_bytes()).hexdigest(),inventory_manifest_sha256=hashlib.sha256((O/'inventory-resolution.json').read_bytes()).hexdigest(),limits=['Source regeneration only; assembly, corpus equivalence, fresh target linking, QEMU whole harness, Thor Normandy and console pending.'])
(O/'generation-summary.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
