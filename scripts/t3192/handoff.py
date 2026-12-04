from pathlib import Path
import hashlib,json,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3192-build'
j=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
data=j(O/'objects.json');rows=data['objects']
for row in rows:
 rec=j(row['receipt']);assert rec['compile_returncode']==0;assert sha(row['path'])==row['sha256']==rec['object']['sha256'];assert all(h['sha256_before']==h['sha256_after']==h['git_blob_sha256']for h in rec['sources']+rec['headers'])
coverage={
 'ticks': 'Actual collector rejects a mocked main tick read rc=77 at wait opening; raw op=4 and cut errors. C0/C1 main CPU endpoints remain valid; wait attribution invalid and remainder unattributed. Not a real Horizon SVC fault.',
 'depth':'Actual ledger accepts 32 scopes, rejects the 33rd with raw op=5/token=0 and cut errors; attribution remains broken, main endpoint CPU is retained.',
 'join':'Actual production SDK join helper with injected failing wait rc=55: no close, same handle, lifetime exit=4/rc=55; retry succeeds with final exit=2. Mock SDK, not a real Horizon join failure.',
 'lifetime':'Actual auxiliary registry on a real std::thread under QEMU: born/return/failed-join/final endpoint entirely between C0/C1; identity and generation stay fixed; failed join retains registry; successful join removes it. Mock ticks 10 to 30. Guest scheduler is not exercised by this case.',
 'guest_lifetime':'Actual collector and production join helper receive guest birth/return/final hooks for slot=7,generation=9 between cuts. Provider and guest scheduler injected; validates rows/endpoints, not actual guest creation in QEMU.',
 'diagnostic':'Actual auxiliary registry marks diagnostic metadata on stable auxiliary identity; birth/return/final all diagnostic=1. Marker may be set after wrapper birth for wait-graph thread; reader must apply any diagnostic=true to the full identity.'}
result=dict(task='T3192',status='COMPONENT_PASS_NOT_FINAL_NRO',parent='1eb47b8ec0ad11ad19d7a985e8c31b433c181ecf',source_commit=data['source_commit'],objects=rows,bank=j(R/'out/t3192/result.json'),regression=j(R/'out/t3192-regression/result.json'),case_coverage=coverage,
 raw_contract=dict(wait_op={'1':'enter','2':'leave','3':'cut','4':'read_error','5':'rejected_depth_or_kind'},lifetime_exit={'0':'birth before guest threadStart, or first auxiliary trampoline entry','1':'guest/user return, not final OS CPU','2':'successful OS wait before handle close; final CPU','4':'failed OS wait; handle retained, rc is wait failure'},aux_identity='slot=-3,role=-10,generation=monotonic registry generation,tid=kernel TID; diagnostic and binding_role are metadata, not identity',join_requirement='Successful threadWaitForExit proves finality. Missing final row or detached thread without successful wait remains partial, never synthesize zero.'),
 integration=['Port only T3192 changes from parent 1eb47b8e, never merge entire component ancestry over final E3/E4 sources.',
 'E3: lift_overlay.c overlay_present pacing sleep must use lf_enter(LF_TIMER)/lf_leave; carry this small delta onto final overlay, compile there.',
 'E4: port sampler native diagnostic start/end and failed-join handle retention into final lift_nro_io.c; supplied writer object is comparison-only, not replacement for final writer fixes.',
 'E2: replace collector/threads/wrapper/2c0/memory/audio and rebuilt changed consumers. Link --wrap=pthread_create AND --wrap=threadWaitForExit; verify final map calls wrappers. SDK libnx newlib.o references threadWaitForExit (nm evidence).',
 'PriorityPendingOpsThread is std::jthread, caught by pthread_create trampoline; CP/pending/audio binding roles are reported as metadata and role aliases deduplicated after auxiliary inventory.',
 'Reader E2: wait read/depth errors invalidate wait breakdown only. Retain independently valid main endpoint CPU and unattributed remainder. Exclude diagnostic identities from game sum; missing birth/final CPU remains unknown.',
 'Require C0..C3 for three complete frames; close requires four real cuts. Existing two-frame regression remains a component test only.'],
 limits=['No physical performance or complete global CPU coverage claim.',
 'Auxiliary birth is first trampoline/user entry: pre-entry OS startup CPU is outside that lifecycle span. Guest birth is before threadStart.',
 'Wrapper coverage requires final link flags. SDK/native threads outside pthread wrapper and explicit audio/sampler/heartbeat hooks, driver threads, detached threads lacking final join, and abrupt pthread_exit paths outside cleanup remain unaccredited.',
 'Auxiliary registry capacity=64; exhaustion returns registry_result=-7 persistently, never a complete sum. Sequential kernel reads have wall bounds; no atomic snapshot claim.',
 'All ten objects compile with generated receipts, but IO/overlay must be recomposed over final peers. Final NRO/map/reader/image/physical verification is pending.'])
(O/'handoff.json').write_text(json.dumps(result,indent=2));p=W/'metadata/tasks/T3192/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(result,indent=2));print('PASS 10 object receipts, raw rows and per-case coverage handoff')
