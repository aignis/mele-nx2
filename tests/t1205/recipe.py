from pathlib import Path
import json,hashlib,subprocess,struct,collections
R=Path(__file__).resolve().parents[2];O=R/'out/t1205';D=Path('/mnt/v/masseffect/me1-sw2/out/t1205')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
coverage=collections.Counter();total=0;valid_functions=collections.Counter()
for p in D.glob('*-bench-1.bin'):
 b=p.read_bytes();magic,size,count,lost=struct.unpack_from('<4Q',b);assert magic==0x31324650 and size==72 and len(b)==32+72*count
 for row in struct.iter_unpack('<9Q',b[32:]):
  coverage[row[6]]+=1;total+=1
  assert bool(row[4])==(row[6]==1)
  if row[6]==1:valid_functions[hex(row[4])]+=1
c=json.loads((O/'corpus.json').read_text());g=Path('/mnt/v/masseffect/me1-sw2/out/profiler84-reassembly/receipt.json');gate=json.loads(g.read_text());assert gate['status']=='PASS_NORMALIZED' and gate['attempted']==466 and gate['input_manifest_sha256']==c['source_manifest_sha256'];n=json.loads((O/'native-summary.json').read_text())
recipe=dict(task='T1205 (profiler por fiber)',reference='84 f3d2e32abe4d41d9b773c97bcdeef722beaf7c57',status='EXPERIMENTAL_NOT_PROMOTED',
 steps=[
 'Run python3 tests/t1205/check.py for integrated QEMU, ABI, sanitizers and Switch overlay compilation.',
 'Run python3 tests/t1205/corpus.py using frozen out/profiler84-inputs/compilation-manifest.json; every object is isolated under this worktree/out/t1205.',
 'T1210 passes all466 normalized uninstrumented objects for this input manifest; retain its receipt hash and revalidate if any input changes.',
 'Gather actual effective84 runtime sources and compiler flags; run overlay.py EFFECTIVE_SOURCE_ROOT NEW_OVERLAY_DIR. The compiled example overlays use f3d2e32a repository sources and are compilation fixtures, not evidence of effective runtime source equivalence.',
 'Build guest_context.c, lift_threads.c, lift_nro_io.c, runtime_lift.c from those overlays with effective84 flags and -Iruntime/switch/profiler. Compile the profiler core with -mtp=soft -fPIE; link libguest_profiler.a and isolated profiler-corpus.rsp.',
 'Keep independent default PF_BUILD_ENABLE=0; build/choose ON before guest initialization only. pf_configure is one-shot and main invokes it before guest startup. Freeze choice in run receipt.',
 'Keep all other CPU/HLE/render policies and objects exact84. Use distinct NRO name; perform clean run-link, check_nro and payload hash receipt; do not deploy.',
 'Sampler calls pf_sample(monotonic_ns) at existing 1 Hz independently of diagnostic logging. Stop sampler before pf_records or file output; write final pf_lost and fixed-size records once, outside guest/sample hooks.'
 ],
 reassembly_gate=dict(path=str(g),sha256=sha(g),status=gate['status'],counts=gate['counts'],scope='Exact allocated sections, normalized symbols and allocated relocations; not full-file byte identity'),
 library=dict(path=str(O/'libguest_profiler.a'),sha256=sha(O/'libguest_profiler.a'),abi='AArch64 libnx soft TLS, PIE, no guest CPU ABI changes'),
 corpus=dict(rsp=str(O/'profiler-corpus.rsp'),manifest=str(O/'corpus.json'),objects=len(c['objects']),totals=c['totals']),
 model=dict(stack='Bounded logical guest call stack per existing LiftGuestContext identity; no guest memory reads/writes',thread_identity='Opaque native-owner TLS address; not Horizon numeric TID',fiber_identity='Stable profiler slot plus generation; reset tracks context reuse',entry='Explicit root, decreasing host SP calls, equal SP verified tails; function return checks function and SP',tail='PF_TAIL validates balanced caller host frame before direct guest branch',indirect='Existing _recomp_indirect_call enters instrumented guest labels; raw BLR, BR and unknown transfers invalidate before execution',HLE='Existing enter/leave boundaries suppress guest attribution; explicit PF_CALLBACK can certify nested reentry. Unannotated callbacks invalidate until next explicit root',nonlocal_exits='Unknown external calls, indirect branches, nonstandard returns and cross-function local jumps invalidate; arbitrary native exceptions/unregistered assembly outside those boundaries remain uncovered',publication='Per-fiber atomic lock; sampler try-lock emits BUSY with no function on contention; one sampler, bounded append-only buffer, no per-sample allocation/formatting/I/O'),
 useful_coverage=dict(scope='Synthetic native fixture only, not the game',samples=total,status_counts=dict(coverage),valid_functions=dict(valid_functions),valid_fraction=coverage[1]/total if total else 0,game_measured=False,Switch_Horizon_validated=False,notes=['These are logical guest function samples, including runtime helper glue charged to its guest caller. They are not interrupted PC samples or exclusive guest instruction CPU times.','Sleeping/inactive fibers and HLE are not guest attribution. No sampled scheduler cause, GPU, frame time, or game performance claim.','Calls to uncertified native helpers invalidate the remaining root. This intentionally limits useful game coverage; it has not been measured in a composed NRO.','Registry capacity64, depth128, records4096. Excess samples increment final losses; depth overflow latches invalidity. One sampler only.']),
 wire=dict(byte_order='little endian',record_size=72,record_fields=['monotonic_ns','opaque_thread','fiber_slot','generation','guest_function_or_zero','depth','coverage','cumulative_lost','stack_overflows'],status_values={'1':'VALID','2':'UNROOTED','4':'UNKNOWN_EXIT','8':'STACK_OVERFLOW','16':'MISMATCH','32':'HLE','64':'BUSY','128':'INACTIVE'},binary_fixture_header=['magic 0x31324650 u64','record size u64','record count u64','final lost u64']),
 native=n,not_done=['E2 separate NRO composition and payload review','Game OFF/ON overhead and useful coverage','Horizon validation'],ftp=False,physical_switch_test=False)
(O/'reference-reassembly.json').write_bytes(g.read_bytes())
(O/'e2-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
print('recipe',total,'native samples',dict(coverage),'useful fraction',recipe['useful_coverage']['valid_fraction'])
