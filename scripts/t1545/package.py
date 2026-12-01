from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-partial-stop');S=O/'source';S.mkdir(exist_ok=True)
base='5ce95f6db23c1c0180348f743682a760ce8244b1';commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
results=json.loads((O/'results.json').read_text());assert len(results)==15
proof=json.loads((O/'switch-results.json').read_text());assert len([k for k in proof if k.endswith('equivalent')])==10
assert all(v for k,v in proof.items() if k.endswith('equivalent'))
prod=proof['production_partial_no_complete_certificate']
for name,h in prod.items():assert sha(O/'binary'/name)==h,name
changed=subprocess.check_output(['git','-C',str(R),'diff','--name-only',base,commit],text=True).splitlines()
for rel in changed:
 if rel.startswith('runtime/'):
  target=S/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,target)
(O/'delta.patch').write_bytes(subprocess.check_output(['git','-C',str(R),'diff','--binary',base,commit]))
for name in ['run.py','switch_check.py','test_partial.c','failure.S','package.py']:shutil.copyfile(R/'scripts/t1545'/name,O/name)
shutil.copyfile(R/'runtime/switch/source/partial-mode.h',O/'partial-mode.h')
(O/'RECIPE.txt').write_text((R/'scripts/t1545/recipe.txt').read_text().replace('@COMMIT@',commit))
replacements=['runtime_lift.o','lift_threads.o','lift_dispatch.o','lift_audio_sw2.o','lift_nro_io.o','lift_session.o','lift_sync.o','lift_terminal_record.o','lift_terminal_exit.o','sw_libc_shims.o']
new=['lift_safe_dispatch.o','partial-mode.o','safe_dispatch_guest.o']
effective=json.loads((O.parent/'127-jumptable-corpus-prepared/receipt.json').read_text())
binding=dict(schema='130-bounded-partial-runtime-v1',base=base,commit=commit,candidate_ready=False,cpu_input=None,target='out/130-bounded-dispatch-prepared',policy='exact same-owner LOCAL JMP only; soft-flag modeling OFF in CPU input',complete_coverage_certificate=False,quiescence='UNKNOWN',teardown='FORBIDDEN',replacements={n:prod[n] for n in replacements},additions={n:prod[n] for n in new},archive_sha256=prod['libpartial-runtime.a'],metadata_linker_script='source/runtime/switch/source/safe_dispatch_metadata.ld',reference_runtime=effective['runtime'],base_receipt_sha256=sha(O.parent/'127-jumptable-corpus-prepared/receipt.json'),required_cpu_evidence=['exact CPU objects/owner metadata hashes','same-owner LOCAL JMP proofs','soft-flags modeling OFF','base127 equivalence and preserved code_111','CPU ABI regressions'],next_checks=['clean link','check_nro','review','ISA'])
(O/'composition-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
preserved={name:sha(O.parent/name/'SHA256SUMS') for name in ['126-jumptable-savedata-prepared','127-jumptable-corpus-prepared','128-normandy-profile-prepared','128-normandy-profile-fixed','129-savedata-stat-prepared']}
receipt=dict(task='T1545',commit=commit,base=base,runtime_ready=True,candidate_ready=False,tests=len(results),changed_files=changed,source_hashes={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()},binding_sha256=sha(O/'composition-binding.json'),prior_manifests=preserved)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts)
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in files))
print(json.dumps(dict(commit=commit,hashes=len(files),tests=len(results),archive=prod['libpartial-runtime.a'],candidate_ready=False)))
