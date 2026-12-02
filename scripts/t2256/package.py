"""Package compile-accredited inputs for E2; failed semantics never becomes a PASS."""
from pathlib import Path
import hashlib,json,subprocess,sys,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2256-f3-complete';P=R/'out/t2249-f3-abi2'
os.environ.update(GIT_DIR='/mnt/v/masseffect/me1-sw2/.git/worktrees/wt-e1-plan-runtime',GIT_COMMON_DIR='/mnt/v/masseffect/me1-sw2/.git',GIT_WORK_TREE=str(W))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compute_receipt_digest
sys.path.insert(0,str(W/'scripts'));from cpu_abi import ABI_ID,tags
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2)+'\n')
sw=read(O/'corpus-receipt.json');th=read(O/'thor-corpus-receipt.json');g=read(P/'generation.json');t=read(P/'transforms.json');d=read(O/'dispatch-generation.json');syn=read(O/'guest_modules_synth.compile.json')
assert sw['object_count']==th['object_count']==466 and sw['preserved_valid_objects']==465 and sw['recompiled_objects']==1
assert g['generator_commit']=='25eaa5c77257eac50b494e61e1f8aad1529aca94' and g['returncode']==0 and g['profiler'] is False
transforms=[]
for path,configuration,command in [('tools/macho_asm_to_elf.py',{'convert_all_466':True},t['conversions'][0]['command']),('tools/rewrite_flagm2.py',{'entry_stats':True},t['flagm2_command']),('scripts/t2249/tag_abi.py',{'numbered_only':True,'preserved_existing_compiles':465},['python3','scripts/t2249/tag_abi.py','INPUT','OUTPUT'])]:
 blob=subprocess.check_output(['git','-C',str(W),'show',t['game_commit']+':'+path]);assert hashlib.sha256(blob).hexdigest()==t['tools'][path]
 transforms.append(dict(path=path,commit=t['game_commit'],sha256=t['tools'][path],configuration=configuration,command=command))
for x,configuration in [(syn['transformations'][0],{'synthetic_only':True,'code_bytes_unchanged':True}),(d,{'dispatch_all_466':True,'entries':th['dispatch_entries']})]:
 z=x['script'];assert z['git_blob_sha256']==z['sha256_before']==z['sha256_after'];transforms.append(dict(path=z['git_path'],commit=z['commit'],sha256=z['sha256_before'],configuration=configuration,command=x['command']))
transform_sha=hashlib.sha256(json.dumps(transforms,sort_keys=True,separators=(',',':')).encode()).hexdigest();targets={}
for target,rows in [('switch',sw['rows']),('thor',th['rows'])]:
 output=[];support=[]
 allrows=rows+[x for x in th['support'] if x['target']==target]
 for x in allrows:
  obj=Path(x['object']);cr=Path(x['compile_receipt']);r=read(cr);assert sha(obj)==x['object_sha256']==r['object']['sha256'] and sha(cr)==x['compile_receipt_sha256'];assert r['compile_returncode']==0 and r['receipt_digest_sha256']==compute_receipt_digest(r)
  assert tags(obj)==[ABI_ID]
  s=r['sources'][0];assert s['sha256_before']==s['sha256_after']==sha(s['local_path'])
  source_sha=x.get('source_sha256',s['sha256_before']);assert source_sha==s['sha256_before']
  bound=dict(schema=1,generation_id=sw['generation_id'],generator_commit=g['generator_commit'],transformations_sha256=transform_sha,profiler=False,target=target,member=x['name'],object_sha256=sha(obj),compile_returncode=r['compile_returncode'],command=r['command'],toolchain=r['toolchain'],source_sha256=source_sha,compiler_receipt=str(cr),compiler_receipt_sha256=sha(cr),compiler_receipt_digest_sha256=r['receipt_digest_sha256'],note='Binding envelope derived from unchanged compiler-produced receipt; does not replace it or claim semantic acceptance.')
  rp=O/'bindings'/target/(x['name']+'.json');save(rp,bound);entry=dict(member=x['name'],path=str(obj),sha256=sha(obj),receipt=str(rp),receipt_sha256=sha(rp));(support if x in allrows[len(rows):] else output).append(entry)
 assert len(output)==466 and len(support)==1
 targets[target]=dict(objects=output,support=support)
for a,b in zip(sorted(sw['rows'],key=lambda x:x['name']),sorted(th['rows'],key=lambda x:x['name'])):assert a['name']==b['name'] and a['source_sha256']==b['source_sha256']
manifest=dict(schema=1,task='T2256',status='COMPILE_INPUTS_COMPLETE_QEMU_FAILED_NOT_ACCEPTED',generation_id=sw['generation_id'],profiler=False,parity=True,generator=dict(commit=g['generator_commit'],remote_commit=g['generator_commit'],configuration=dict(PF_liveness=True,CF_OF_AF_conservative=True,saved_CFG_boundaries=True,context_helper='_recomp_guest_context_v2',profiler=False),command=g['command'],toolchain=dict(version='go1.27.4',target='windows/amd64',binary_sha256=g['generator_executable_sha256'],vcs_modified=True,source_manifest_sha256=sha(P/'generator-sources.json'),source_manifest_scope='Tracked Go sources and module files matched committed blobs at generation; see manifest; vcs.modified metadata remains explicit.')),transformations=transforms,targets=targets,gates=dict(source_inventory='PASS466',unique_ABI2='PASS466_each_target',fresh_Thor_link='PASS_466_plus_dispatch',probe_rebase='PASS_exact_guest_source_and_ELF_words',fresh_QEMU64='FAIL_SIGTRAP_first_case',whole_harness_QEMU='NOT_RUN',Thor_Normandy='NOT_RUN_GATE_OPEN',Switch_composition='E2_PENDING',console='NOT_READY'),limits=['Compilation and input-binding only; no functional/ISA/performance/global acceptance.','No numbered source regenerated or Switch object recompiled in T2256.','First native bank attempt used a conflicting low executable mapping and failed; corrected placement passed native64, fresh ARM excerpts then hit SIGTRAP with zero records.','Investigate absent local indirect-jump destinations in relifted function before any new candidate is accepted.'])
save(O/'delivery-manifest.json',manifest)
native=O/'native-fresh-qemu64-v2.bin';arm=O/'arm-fresh-qemu64-v2.bin'
problem=dict(task='T2256',status='FAIL_FRESH_QEMU64',native_records=native.stat().st_size//656,arm_records=arm.stat().st_size//656,native_bytes=native.stat().st_size,arm_bytes=arm.stat().st_size,native_sha256=sha(native),arm_sha256=sha(arm),arm_returncode=-5,guest_indirect_branch='0x7e595',first_expected_target='0x7e597',observed_emitted_tail=['mov x0, x24','ldr x30, [sp], #16','b _recomp_indirect_jump','cfinv'],reference='out/127-cpu-jumptables/t1511/qemu/arm.S has explicit local target ladder',missing_dispatch_entries=['_fn_0x7e597','_fn_0x7e5b9','_fn_0x7f09a','_fn_0x7e578'],suspected_component='cmd/t2213 reemit saved CFG supplies instruction/block boundaries without recovered indirect jump metadata; diagnosis requires investigation',new_attempts='Stopped; no third bank attempt or Thor launch')
save(O/'qemu-failure.json',problem)
print('INPUTS COMPLETE: 466 per target, one ABI2 each, preserved465, dispatch75320; semantic acceptance BLOCKED by fresh QEMU')
