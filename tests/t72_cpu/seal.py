"""Seal T882 objects and exact72 policy; release only for PC evaluation."""
from pathlib import Path
import hashlib,json,subprocess,sys
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu';f=o/'final';h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(r/'scripts'));from cpu_abi import require,ABI_ID
from t882_runtime_policy import require as policy_require,BASE
rows=json.loads((f/'corpus.json').read_text());rt=json.loads((f/'runtime.json').read_text());assert len(rows)==466 and len(rt['objects'])==16
paths=[x['candidate'] for x in rows]+[x['object'] for x in rt['objects']];assert len(require(paths))==482
for x in rows:assert h(x['candidate'])==x['sha256'] and h(x['candidate_source'])==x['source_sha256']
source_hashes={}
for x in rt['objects']:
 assert h(x['object'])==x['sha256'] and h(x['depfile'])==x['depfile_sha256']
 for token in Path(x['depfile']).read_text().replace('\\\n',' ').split():
  p=Path(token)
  if token.startswith('/home/icasula/') and p.is_file():
   assert token.startswith(str(r)+'/'),token
   source_hashes[str(p)]=h(p)
policy=json.loads((f/'runtime-policy72.json').read_text());assert policy_require(policy)==16
v=json.loads((f/'verify.json').read_text());assert v['hooks']==15 and v['no_new_deletion_sites'] and v['overlaps']==0
banks=json.loads((o/'banks/results.json').read_text());assert len(banks)==12 and all(x['returncode']==0 for x in banks)
audit=json.loads((f/'audit.json').read_text());assert 'lift_fixed720_stub' in audit['corpus_frontiers'] and audit['corpus_frontiers']['lift_fixed720_stub']==15
assert json.loads((f/'fast-reentry/results.json').read_text())['rc']==0
assert json.loads((f/'fast-reentry/negative.json').read_text())['returncode']==-5
assert json.loads((f/'boundaries/negative.json').read_text())['returncode']==-5
assert not subprocess.check_output(['git','-C',str(r),'diff',BASE,'--','renderer'])
(f/'runtime-replacements.rsp').write_text(''.join(x['object']+'\n' for x in rt['objects']))
head=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
commands=['python3 tests/t72_cpu/corpus.py','python3 tests/t72_cpu/runtime.py','python3 tests/t72_cpu/baseline_runtime.py','python3 tests/t72_cpu/verify.py','python3 tests/t72_cpu/banks.py','python3 tests/t72_cpu/probe_boundary.py','python3 tests/t72_cpu/probe_negative.py','python3 tests/t72_cpu/fast_reentry.py','python3 tests/t72_cpu/fast_negative.py','python3 tests/t72_cpu/policy.py','python3 tests/t72_cpu/runtime_audit.py','python3 tests/t72_cpu/audit.py','python3 tests/t72_cpu/seal.py']
pc_reference=Path('/home/icasula/e2-t886-pc72')
pc_recipe=dict(reference_commit='7ffe0262',reference_recipe=str(pc_reference/'tests/t886/build72.py'),reference_receipt=str(pc_reference/'out/t886/final-delivery.json'),candidate_source_root=str(r),corpus_rsp=str(f/'switch-corpus.rsp'),runtime_source='Rebuild Linux runtime from this candidate tree using E2/T886 Linux adaptations identically to the72 control; supplied Horizon runtime objects are audit artifacts and must NOT be linked into Linux.',required_runtime_rebuild=['guest_call','guest_context','guest_context_asm','dispatch_guest','sw_trampoline','bink_yield','oodle_hle','sw_threads_asm','lift_spin_yield','sw_libc_shims','sw_libm_shims','lift_threads','lift_dispatch','lift_videoout','dispatch_gen','lift_fixed720_probe'],required_candidate_flags='LIFT_INDIRECT_ROW_CACHE for dispatch_guest.o and dispatch_gen.o; regenerate dispatch_gen_patched.c and sw_trampoline.S with candidate generators; ABI3 context header for all dependent objects. Preserve E2 baseline Linux platform flags, use ME1_FAST_HLE=1 environment identically in both.',fixed720='Preserve E2 exact72 fixed720_host.c adaptation and link candidate ABI3 lift_fixed720_probe.S with its guest_context_asm.h include.',prohibited=['Horizon objects in Linux','reuse ABI2 runtime/generated objects','change input/timer/workload to claim gain','console release before substantial equivalent-work PC improvement'],bench_execution=False)
recipe=dict(base=BASE,source_commit=head,includes=[74,'75b',76,77,78,79],commands=commands,corpus_compiler=['clang-19','--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c'],runtime_command=rt['command'],DEFINES='Exact72 value -MD -DLIFT_NOLOG -DME1_FAST_HLE=1 inherited through environment; make argv has no DEFINES assignment',policy='effective72_FAST_HLE1;HEAP1;SIX_CORE1;NOLOG;ring0',pc=pc_recipe,output_reproduction='Use fresh output directories; accredited immutable predecessor sources/manifests are recorded in corpus provenance and rows.',deletions='Only accredited80 sites mapped into exact71 overlay coordinates; independently revalidate four overlay CFGs, retain any invalidated site. No new deletion opportunity accepted.')
(f/'recipe.json').write_text(json.dumps(recipe,indent=2))
reports=[f/'verify.json',f/'audit.json',f/'corpus.json',f/'runtime.json',f/'runtime-policy72.json',f/'runtime-preflight.json',f/'recipe.json',f/'switch-corpus.rsp',f/'runtime-replacements.rsp',o/'banks/results.json',f/'boundaries/results.json',f/'boundaries/negative.json',f/'fast-reentry/results.json',f/'fast-reentry/negative.json',f/'policy/results.json']
evidence={str(p):h(p) for p in reports}
for x in banks:evidence[x['log']]=h(x['log'])
for x in policy['objects']:
 for path in [x['audit'],x['baseline_audit']]:evidence[path]=h(path)
receipt=dict(task='T882',status='READY_FOR_E2_PC_INTEGRATION_ONLY',source_commit=head,branch='e1/t882-cpu72',base=BASE,cpu_abi=ABI_ID.decode(),corpus_count=466,corpus_rsp=str(f/'switch-corpus.rsp'),runtime_replacements=rt['objects'],runtime_rsp=str(f/'runtime-replacements.rsp'),runtime_platform='aarch64 Horizon/devkitA64; source rebuild required for Linux evaluation',runtime_policy=str(f/'runtime-policy72.json'),recipe=str(f/'recipe.json'),evidence=evidence,source_hashes=source_hashes,checks=v,fast_hle=dict(policy='identical72 FAST_HLE1',initializer_instruction_bytes_and_relocations_equal_installed72=True,per_object_policy_fingerprints=True,policy_cases=112,guards=7,reentry_depth=3,concurrent_fast_reentry_threads=2,concurrent_root_calls=64,missing_refresh_negative_detected=True),retained_cfinv=dict(chunk='code_241.s',overlay_line=1708,reason='71 observation call invalidates one original dead-carry proof; instruction retained'),limitations=['No equivalent-work performance evaluation or20percent improvement accredited','No Linux final link/full-game or renderer execution in this task','QEMU fixtures prove bounded contracts only','No NRO/FTP/console release authorization','No new measurement mechanism; T880 design pending'],NRO=False,FTP=False,physical_validation=False,performance_comparison=False,graphics_modified=False)
(o/'delivery.json').write_text(json.dumps(receipt,indent=2));print('T882_SEALED 466corpus+16runtime; FAST_HLE1 exact72; PC integration only')
