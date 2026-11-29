"""Offline gate for ordinal 9472: verify identity/available inputs before any replay."""
from pathlib import Path
import collections,hashlib,json,re,subprocess,sys
R=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
W=Path('/mnt/v/masseffect/me1-sw2/out');I=W/'t1150';D=W/'t1144';S=Path('/home/icasula/e3-t1141/out/candidate/tree')
CACHE=Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid')
PC=Path('/home/icasula/e3-t1110/out/verified');PREP=Path('/home/icasula/e2-t73-offline-reader/out/t1078/shader-input-9/prepared')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(2*1024*1024),b''):h.update(b)
 return h.hexdigest()
load=lambda p:json.loads(Path(p).read_text())
verified=[]
for row in load(I/'manifest.sha256.json')['files']:
 p=I/Path(row['local']).name;assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'];verified.append(p.name)
build=load(D/'96-dispatch-journal-ME1.build.json');identity=build['build_id'];assert identity=='66ed944554537ef634a25bfabff8a747'
for kind in ['nro','elf']:
 p=D/('96-dispatch-journal-ME1.'+kind);assert p.stat().st_size==build[kind]['bytes'] and sha(p)==build[kind]['sha256']
receipt=load(D/'input-receipt.json');assert receipt==load('/home/icasula/e3-t1141/out/candidate/receipt.json')
assert receipt['source_commit']=='1760546064c09e2ca13fc9b2fd979cb768833273'
assert sha(S.parent/'libshadps4_videocore_sw2.a')==receipt['library_sha256']
for name,h in receipt['new_files'].items():assert sha(S/name)==h
fatal=(I/'t8-fatal.log').read_text().splitlines();session=(I/'session.partial').read_text();assert 'phase=shader_capture_disabled' in session
assert f'build={identity}' in fatal[0] and 'run=16a06c7bd02bca843fdd4e598180228c' in fatal[0]
pattern=re.compile(r'^T1141_CPU ordinal=(\d+) phase=(\w+) event=(\w+) tick=(\d+) result_available=(\d+) result=(-?\d+)$')
rows=[]
for line in fatal:
 m=pattern.match(line)
 if m:rows.append((int(m[1]),m[2],m[3],int(m[4]),int(m[5]),int(m[6])))
assert len(rows)==9472*9
expected=[(ordinal,phase,event) for ordinal in range(1,9473) for phase in ['previous','preparation','dispatch'] for event in ['submit_enter','wait_enter','returned']]
assert [r[:3] for r in rows]==expected
failures=[r for r in rows if r[4] and r[5]];assert failures==[(9472,'dispatch','returned',51792,1,-4)]
assert rows[-9:]==[(9472,p,e,(0 if e=='submit_enter' else tick),int(e=='returned'),(-4 if p=='dispatch' and e=='returned' else 0)) for p,tick in [('previous',51790),('preparation',51791),('dispatch',51792)] for e in ['submit_enter','wait_enter','returned']]
assert 'T1141_CPU_SNAPSHOT returned_key=37891 result=-4 durable_success_key=37890' in fatal
recorded=[l for l in fatal if l.startswith('T1076_ROW ')];assert len(recorded)==128
latest=recorded[-1];assert 'id=1:66747 ' in latest and 'kind=dispatch submit=51792 ' in latest and 'dim=4,1,1 ' in latest and 'cs=00000000d0b46c74 ' in latest and 'ud6=256 adjust=0,0,0' in latest
spans=[tuple(int(v,16) for v in m) for m in re.findall(r'([0-9a-f]+):([0-9a-f]+)\+([0-9a-f]+)',latest)]
assert spans==[(0x44cee0310,0x4f6f7280,0x480),(0x44cee0310,0xa72e7400,0x400),(0x44cee0310,0xd32af000,0x400)]
range_line=next(l for l in fatal if l.startswith('T661_RANGE '));m=re.search(r'host_begin=(\d+) bytes=(\d+) vk_buffer=(\d+)',range_line);host,extent,handle=map(int,m.groups());assert extent==3758096384 and all(h==handle and a+n<=extent for h,a,n in spans)
assert all(a+n<=b or b+z<=a for i,(_,a,n) in enumerate(spans) for _,b,z in spans[i+1:])
channel=next(l for l in fatal if l.startswith('T661_CHANNEL '));assert 'info32=13 ' in channel and 'address_available=0 ' in channel
(O/'interval.log').write_text('\n'.join(l for l in fatal if 'ordinal=9471 ' in l or 'ordinal=9472 ' in l or l.startswith(('T661_','T1141_CPU_SNAPSHOT','T1141_GPU_HINT')))+ '\n'+latest+'\n')
# Existing module is verified as a previous capture; do not equate guest hash to
# the effective permutation selected in the failing run.
name='0x00000000d0b46c74_0.spv';module=CACHE/name
manifest={r['path']:r for r in load(CACHE/'manifest.sha256.json')['files']};assert sha(module)==manifest[name]['sha256']
for root in [PC/'package-85',PC/'package-170']:assert (root/name).read_bytes()==module.read_bytes()
translation=next(r for r in load(PC/'result.json')['translations'] if r['spv']==name)
assert translation['capture']=='shader-input-9' and translation['state']['permutation_hash']==0x00000d0b22be6cf4
raw=module.read_bytes()[88:];assert hashlib.sha256(raw).hexdigest()=='ee909f9068db7480ecc912e4fdb0aaa52058e3e09f02b5878568b4f6d2933ab3'
(O/'candidate.spv').write_bytes(raw);tools=Path('/home/icasula/e3-t480-tools/usr/bin')
subprocess.run([tools/'spirv-val','--target-env','vulkan1.3',O/'candidate.spv'],check=True)
subprocess.run([tools/'spirv-dis',O/'candidate.spv','-o',O/'candidate.spvasm'],check=True)
asm=(O/'candidate.spvasm').read_text();assert 'LocalSize 64 1 1' in asm and asm.count('OpStore ')==1 and 'OpControlBarrier' not in asm and 'OpMemoryBarrier' not in asm
for token in ['%112 = OpLoad %u32_id %111','%114 = OpUGreaterThanEqual %bool_id %112 %113','%123 = OpUGreaterThan %bool_id %ud_6 %113','%ud_6 = OpLoad','OpStore %129 %127']:assert token in asm
# All consumed push data for THIS candidate is present; inactive push bytes are
# not required. Actual buffer contents and physical permutation binding are absent.
captured=load(PREP/'capture.json')
for name_,v in captured['files'].items():assert sha(PREP/name_)==v['sha256']
read_ranges=[]
for line in (PREP/'ranges.tsv').read_text().splitlines():
 a,n,off=map(int,line.split());read_ranges.append(dict(address=a,bytes=n,offset=off))
assert read_ranges==[dict(address=1266695936,bytes=64,offset=0)] and (PREP/'memory.bin').stat().st_size==64
assert all(a+n<=v['address'] or v['address']+v['bytes']<=a for _,a,n in spans for v in read_ranges)
# Translation binary identity: 64 recompiler objects and pipeline-selection code
# match the earlier diagnostic baseline. This still does not bind a runtime key.
old=load(W/'t1098/input-receipt.json');changed=[n for n,h in old['members'].items() if receipt['members'].get(n)!=h]
assert set(changed)=={'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_master_semaphore.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o'}
shader_members=[n for n in receipt['members'] if 'shader_recompiler' in n];assert len(shader_members)==64
contract=load(R/'tests/t1172/source-contract.json');evidence=[]
for name_,v in contract.items():
 p=S/name_;assert sha(p)==v['sha256'];ls=p.read_text().splitlines()
 for first,last in v['ranges']:evidence.append(dict(file=str(p),sha256=v['sha256'],first=first,last=last,lines='\n'.join(f'{i+1}: {ls[i]}' for i in range(first-1,last))))
(O/'source-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
text=lambda n:(S/n).read_text()
direct=text('video_core/renderer_vulkan/vk_rasterizer.cpp').split('void Rasterizer::DispatchDirect()',1)[1].split('void Rasterizer::DispatchIndirect',1)[0]
steps=['if (isolate) drain(T1141::Previous)','if (!BindResources(pipeline))','drain(T1141::Preparation)','pipeline->BindResources(','const auto cmdbuf = scheduler.CommandBuffer()','cmdbuf.bindPipeline(','cmdbuf.dispatch(','if (isolate) mark_dispatch(1)','ResetBindings();','if (isolate) drain(T1141::Dispatch)']
assert [direct.index(s) for s in steps]==sorted(direct.index(s) for s in steps)
assert 'buffer_infos.size() != 3' in direct and 'set_writes.size() != 3' in direct and '!image_infos.empty()' in direct and 'b.buffer == vk::Buffer{T351::imported.buffer}' in direct
assert 'ObtainBuffer(' not in direct.split('drain(T1141::Preparation)',1)[1]
assert 'if(imported_ids.contains(this) && imported_ids.at(this)==id)return false;' in text('video_core/buffer_cache/buffer_cache.cpp')
assert 'scheduler.Finish(); }T351::Destroy();' in text('video_core/buffer_cache/buffer_cache.cpp')
assert 'cmdbuf.pushConstants' in text('video_core/renderer_vulkan/vk_pipeline_common.cpp') and 'pending_pools.emplace_back(curr_pool, master_semaphore->CurrentTick());' in text('video_core/renderer_vulkan/vk_resource_pool.cpp')
reset=text('video_core/renderer_vulkan/vk_rasterizer.h').split('void ResetBindings()',1)[1].split('bool IsComputeMetaClear',1)[0];assert 'bound_images.clear()' in reset and 'buffer_infos.clear()' not in reset and 'set_writes.clear()' not in reset
recipe_path=S.parent/'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o.json';recipe=load(recipe_path)
assert '-DT577_ENABLE=1' in recipe and '-DME1_HOST_IMPORT_BUFFERS=1' in recipe
inventory={}
for name_,root in [('physical96',I),('diagnostic_bank',Path('/home/icasula/e3-t1125/out/host-final')),('shader_cache89',CACHE),('shader_input9',PREP)]:
 inventory[name_]=dict(root=str(root),files=[dict(name=p.name,bytes=p.stat().st_size) for p in root.iterdir() if p.is_file()])
(O/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
bounds=dict(candidate_only=True,global_invocation='g = 64 * group_x + local_x; group_x in [0,3], local_x in [0,63]',g_min=0,g_max=255,binding0_read=[0,4],binding1_max_read=[0,1024],binding2_max_write=[0,1024],in_bounds=True,data_dependent_address=False,predicate='read source if g <= N (binding0[0]); write if also g < ud6=256',consumed_push=dict(ud6=256,adjust=[0,0,0]),barriers_in_shader=False)
missing=dict(physical_variant_binding='ordinal9472 has guest program hash only: need selected permutation/key or effective module SHA and runtime/profile binding',mandatory_control=dict(binding=0,address='0x4f6f7280',bytes=4,when='after successful preparation tick51791, before dispatch tick51792',meaning='N controlling the load/store predicate'),conditional_source=dict(binding=1,address='0xa72e7400',bytes='4 * min(256, N + 1), maximum 1024',when='same frontier'),output_for_complete_oracle=dict(binding=2,address='0xd32af000',bytes='initial unwritten tail if N < 255; full 1024-byte snapshot is sufficient',read_by_candidate_shader=False),interval_operations='pending callbacks and optional GPU diagnostic activation/command stream are not captured; do not assume the interval contains only a shader dispatch')
(O/'missing-inputs.json').write_text(json.dumps(missing,indent=2)+'\n')
lifetime=[
 dict(subject='buffer objects',finding='all three descriptors must reference permanent imported arena; imported BufferId excluded from GC; destructor waits before Destroy',source='buffer_cache.cpp:69,87,1063; vk_rasterizer.cpp:405'),
 dict(subject='descriptor/push CPU storage',finding='member vectors survive both drains; ResetBindings only clears images; no imported buffer is rebound or released on the direct post-preparation path',source='vk_rasterizer.cpp:403-441; vk_rasterizer.h:120'),
 dict(subject='command buffer and bindings',finding='post-preparation CommandBuffer is fetched afresh; constants/descriptors/pipeline are rebound there, not inherited from the completed preparation command buffer',source='vk_rasterizer.cpp:423-426; vk_pipeline_common.cpp:22-56'),
 dict(subject='descriptor fallback lifetime',finding='pool reuse is gated by master semaphore tick; actual push-descriptor versus pool path is not logged',source='vk_resource_pool.cpp:150-160'),
 dict(subject='interval boundaries',finding='preparation Flush allocates/begins next command buffer and pops ready callbacks BEFORE the CPU wait; dispatch interval includes the breadcrumb barriers/fill and potentially query/event/checkpoint work',source='vk_scheduler.cpp:483-567; t1076_vk.h:73-93'),
 dict(subject='contents and coherency',finding='permanent handle lifetime does not prove content stability; captured metadata contains no resource bytes or CPU-write chronology. No causal UAF/coherency correction is justified by this evidence',source='t351_host_import.h:75-93; missing-inputs.json')]
slm=W/'t1167/libshadps4_videocore_sw2.a';assert sha(slm)=='14f6a817e96ea21ba23e52dd49e4060b3d00e1ba584e2d98523604d7c7787174'
result=dict(task='T1172 (reproduccion offline del intervalo)',audit_commit=subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip(),status='BLOCKED_MISSING_ESSENTIAL_INPUTS',replay_built=False,fabricated_payload=False,product_source_changed=False,cause_of_DeviceLost='NOT ESTABLISHED',reference=dict(build=identity,run='16a06c7bd02bca843fdd4e598180228c',nro_sha256=build['nro']['sha256'],elf_sha256=build['elf']['sha256'],library_sha256=receipt['library_sha256'],source_commit=receipt['source_commit'],rasterizer_recipe_sha256=sha(recipe_path),T577_compiled=True,optional_diagnostic_runtime_activation='not captured',capture_files_verified=len(verified)),frontier=dict(ordinal=9472,previous_success_tick=51790,preparation_success_tick=51791,dispatch_failure_tick=51792,result=-4,guest_program='0xd0b46c74',latest_recorded_id=66747,post_loss_gpu_hint_used_as_confirmation=False,confirmed_success_key=37890,channel_class='GR exception / SW notify; no decoded fault address'),resources=[dict(binding=i,buffer=hex(h),guest_address=hex(a),bytes=n,host_address=hex(host+a)) for i,(h,a,n) in enumerate(spans)],candidate_variant=dict(guest_program='0xd0b46c74',permutation_index=0,key='0x00000d0b22be6cf4',raw_spirv_sha256=hashlib.sha256(raw).hexdigest(),cache_container_sha256=sha(module),source_capture_build=captured['build'],source_capture_run=captured['run'],matches_two_PC_regenerations=True,recompiler_objects_unchanged=64,physical_ordinal_binding_proven=False),bounds=bounds,missing=missing,lifetime=lifetime,banks=dict(target_shader_input_capture_bytes=64,target_resource_overlap_bytes=0,diagnostic_shader='existing lavapipe glue bank uses empty main, not this guest shader'),slm_artifacts_preserved=dict(library_sha256=sha(slm),modified=False),files={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file()})
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
print('VERIFIED: exact96 + run files; previous/preparation successful, dispatch tick51792 failed. Candidate variant0 validates and is statically in bounds.')
print('BLOCKED: physical variant binding, N at 0x4f6f7280 (4 B), source prefix at 0xa72e7400 (up to 1024 B); no target resource bytes in audited banks. No replay or product patch; SLM preserved.')
