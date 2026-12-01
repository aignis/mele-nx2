from pathlib import Path
import subprocess,json,hashlib,shutil,re
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/130-producer-integration');B=Path('/home/icasula/e2-t1536-test/switch');BASE='5ce95f6dbe45df1c' # full base is resolved below
base=subprocess.check_output(['git','-C',str(R),'rev-parse','5ce95f6db'],text=True).strip();commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert len(json.loads((O/'results.json').read_text()))==15
proof=json.loads((O/'switch-results.json').read_text());assert all(proof[k] for k in ['lift_threads.c-OFF-equivalent','runtime_lift.c-OFF-equivalent','lift_audio_sw2.c-OFF-equivalent','generated-HLE-OFF-equivalent'])
S=O/'source';S.mkdir(exist_ok=True)
changed=subprocess.check_output(['git','-C',str(R),'diff','--name-only',base,commit],text=True).splitlines()
for rel in changed:
 if rel.startswith('runtime/'):
  target=S/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/rel,target)
(O/'delta.patch').write_bytes(subprocess.check_output(['git','-C',str(R),'diff','--binary',base,commit]))
shutil.copyfile(R/'scripts/t1536/producer-contract.json',O/'producer-contract.json')
T=O/'tests';T.mkdir(exist_ok=True)
for name in ['run.py','switch_check.py','test_producers.c','package.py']:shutil.copyfile(R/'scripts/t1536'/name,T/name)
# Test-only objects are explicitly quarantined from composition payload.
D=O/'objects-test-only';D.mkdir(exist_ok=True)
objects=['lift_safe_dispatch.c-on.o','lift_safe_producers.c-on.o','lift_threads.c-on.o','runtime_lift.c-on.o','lift_audio_sw2.c-on.o','modified-hle-on.o']
for name in objects:shutil.copyfile(B/name,D/name)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(D/'libproducer-test-only.a'),*[str(D/n) for n in objects]],check=True)
preserved={}
for name in ['126-jumptable-savedata-prepared','127-jumptable-corpus-prepared','128-normandy-profile-prepared','128-normandy-profile-fixed','129-savedata-stat-prepared']:
 folder=O.parent/name;expected={line.split(maxsplit=1)[1]:line.split()[0] for line in (folder/'SHA256SUMS').read_text().splitlines() if line.strip()}
 nro=next(folder.glob('*.nro'));assert expected[nro.name]==sha(nro),name;preserved[name]={'nro_sha256':expected[nro.name],'receipt_sha256':sha(folder/'receipt.json')}
link=json.loads((O.parent/'127-jumptable-corpus-prepared/link-command.json').read_text());inventory=re.findall(r'-o ([^ ]+\.o)',link['command'][1])
recipe=r"""V:\masseffect\me1-sw2\out\130-producer-integration\RECIPE.txt
T1536 (productores de despacho). Source integration package READY FOR REVIEW, default OFF; GAME ON BLOCKED. No NRO, graphics or CPU flag changes, no FTP.
Base: exact 127 composition {base}. Worktree /home/icasula/e2-t1536-producers, branch e2/t1536-producers, commit {commit}.
First interface was published before implementation. producer-contract.json revision 2 is authoritative: roles 0..10, graphics remains role 5 for E3. Header source/runtime/switch/source/lift_safe_producers.h supports C and C++.
Apply delta.patch once to 127 sources. The runtime has actual entry, native launch/create, HLE/callback and audio hooks. Fibers explicitly park on ON. Frontend polls a CLOCK_MONOTONIC deadline before old teardown and parks; ON audio atexit also parks. No unproven longjmp or resource close is introduced.
The included core delegates role acknowledgement from unbind to the registry: one returning instance cannot acknowledge a complete role. Do not link the original E1 core alongside this core. Metadata rows/layout and CPU flag arithmetic were not changed. Reconcile upstream core changes and rerun before composition.
Default OFF does not add object files to the existing linker or define any feature macro. Stripped Switch payloads are byte-identical to base source builds for main, threads, audio and actual Makefile-generated HLE; no equivalence to a newly linked NRO is claimed. New OFF units are empty.
ON compilation requires TEST_ONLY for this package; production registry compilation rejects the absent LIFT_SAFE_PRODUCERS_CERTIFIED gate. This is deliberate: no game certificate, real game join/wake oracles, diagnostic writer leases or fiber recovery proof are supplied. See every role's BLOCKED_ON status in producer-contract.json. Do not define that certificate to bypass these blockers.
objects-test-only/libproducer-test-only.a and its six objects are compile evidence only, NEVER NRO replacement payload. No existing Makefile/link inputs were changed. For a future ON composition, complete all role proofs, E3 graphics integration and E1 CPU/corpus controls first; then add exactly one registry/core plus the bridge/metadata and rerun tests/review/ISA/check_nro. This package alone authorizes only OFF source integration.
Reproduce in the worktree: python3 scripts/t1536/run.py ; python3 scripts/t1536/switch_check.py ; python3 scripts/t1536/package.py. Test scripts reference the preserved profiler headers /home/icasula/e2-t1214-profiler/runtime/switch/profiler and devkitA64/libnx under /opt/devkitpro. They do not alter 126-129.
PASS: five real-pthread coordinator scenarios on host, ASan/UBSan and QEMU ARM64 (15 passes): actual stop/wake/join, nested callback/reentry leases, new-work rejection, two same-role instances, parked abort, blocked producer, blocked/failed closer, exactly-once close, sticky timeout PARTIAL and no early resource close. C++ consumer header compilation passes. Actual Switch source hooks compile ON TEST_ONLY and OFF, including generated HLE. Fixtures exercise the adapter lifecycle; they do not prove whole-game producer coverage, actual Horizon stop, safe corpus, final ISA or shutdown.
Preservation receipt checks NRO hashes against existing manifests for 126, 127, 128 original/corrected and 129. No previous delivery is regenerated. No run or console touched.
"""
(O/'RECIPE.txt').write_text(recipe.format(base=base,commit=commit))
receipt=dict(task='T1536',commit=commit,base=base,default_off_source_ready=True,game_on_ready=False,composition_payload_ready=False,tests=15,changed_files=changed,base_runtime_objects=inventory,preserved=preserved,blocked_roles=list(range(11)),source_sha256={str(p.relative_to(S)):sha(p) for p in S.rglob('*') if p.is_file()})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
files=sorted(p for p in O.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts)
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in files))
print(json.dumps(dict(commit=commit,files=len(files),preserved=len(preserved),game_on='BLOCKED')))
