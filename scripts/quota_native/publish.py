"""Bind T1800 single replacement to effective I01 inputs; preserve partial provenance."""
from pathlib import Path
import json,hashlib,subprocess,shutil,datetime
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/quota-native';I=R/'out/night-20261201/I01-dispatch-control'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
parent=read(I/'verification.json');pre=read(I/'preflight.json');items=read(I/'frozen-inputs.json')
for sub in pre['substitution']:
 matches=[x for x in items if Path(x['path']).name==sub['name']];assert len(matches)==1;matches[0].update(sub['after'])
assert len(items)==546
for x in items:assert sha(x['path'])==x['sha256'],x['path']
old=next(x.copy() for x in items if Path(x['path']).name=='bare_dispatch_guest.o');assert old['sha256']=='d0db8daf78896c1bf47905df01729c34ddcc065eb564e8bf4154666dc7caac0f'
obj=O/'bare_dispatch_guest.o';receipt=read(O/'bare_dispatch_guest.o.receipt.json');assert sha(obj)==receipt['object']['sha256']
for x in items:
 if Path(x['path']).name=='bare_dispatch_guest.o':x.update(path=str(obj),sha256=sha(obj),bytes=obj.stat().st_size)
(O/'frozen-effective-inputs.json').write_text(json.dumps(items,indent=2))
for f in ['results.json','results-extended.json','results-gates.json']:
 assert all(t['returncode']==0 for t in read(O/f)['tests']),f
assert 'PRODUCTION_LIFECYCLE_BASELINE_LATCH_PASS' in (O/'baseline.log').read_text()
assert read(O/'transform-analysis.json')['inverse_exact']
isa=read(O/'bare_dispatch_guest.o.isa.json');assert not isa['prohibited'] and not isa['observed_sme_sve']
# Preserve actual C provider and dependencies used in host testing with exact content hashes.
src=Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/lift_threads.c');snap=O/'production-source';snap.mkdir(exist_ok=True)
shutil.copy2(src,snap/src.name)
identity=dict(source=str(src),sha256=sha(src),snapshot='production-source/lift_threads.c',testing='whole C source and real TLS; Linux host backend. profiler/affinity observation callbacks are no-op, guest-launch trap; real scheduler and extracted production ctx_switch in QEMU cooperative yield bank')
(O/'production-provider.json').write_text(json.dumps(identity,indent=2))
for p in H.iterdir():
 if p.is_file():shutil.copy2(p,O/p.name)
parent_hash=sha(I/'verification.json')
d=read(O/'compose-recipe.json');d.update(status='OBJECTS_READY_UNIT_ORACLES_PASS',objects_ready=True,delivery_classification='PARTIAL_DIAGNOSTIC',parent_sha256=parent_hash,parent_nro_sha256=parent['artifacts']['nro']['sha256'],substitution=[dict(name='bare_dispatch_guest.o',before=old,after=dict(path='out/night-20261201/quota-native/bare_dispatch_guest.o',sha256=sha(obj),bytes=obj.stat().st_size),receipt='out/night-20261201/quota-native/bare_dispatch_guest.o.receipt.json')],unchanged_I01_inputs=545,checks=dict(production_native_latch=True,threshold4095=True,native_quotas=[0,1,2,4096,4294967295],principal_worker_callbacks_two_threads=True,cooperative_real_yield=True,cooperative_guard_matrix=True,CALL_JMP_ABI=True,NZCV_patterns=['A','0','F','5'],software_flags_fast_unchanged=True,diagnostic_sampling_gates=True,compile_gates_trace_diagnostic=True,reentry_cadence65536=True,concurrent_dispatches_per_mode=160000,host_absent=True,ASan=True,UBSan=True,TSan=True,incremental_ISA=True),limits=['No link, NRO, startup approval, final-linked ISA or FTP in T1800; these remain delivery gates.','No physical frequency, benefit or performance claim.','Sanitizers cover production C lifecycle, not AArch64 assembly; QEMU covers assembly and actual cooperative context switch.','ABI snapshot fixture serialized; separate route fixture executes shared cache concurrently.','Inherited I01 objects preserved by hash, source-to-object provenance incomplete; no PASS global.'],compile_source_commit=receipt.get('source_commit',read(O/'precompile-remote.json')['commit']),created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'compose-recipe.json').write_text(json.dumps(d,indent=2))
# Bind the final evidence set without self-reference.
files={p.name:sha(p) for p in O.iterdir() if p.is_file() and p.name!='evidence-hashes.json'};(O/'evidence-hashes.json').write_text(json.dumps(files,indent=2));print('PUBLISHED',sha(obj),'546 effective inputs; only bare_dispatch_guest.o replaced')
