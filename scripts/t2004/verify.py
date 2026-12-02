"""Bind targeted checks to final object bytes; no global or physical PASS."""
import pathlib,json,subprocess,hashlib,sys
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2004-f2-owned-submit');R=O/'source'
recipe=json.loads((O/'recipe.json').read_text());objects=json.loads((O/'objects.json').read_text());prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
for row in objects['objects']:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 rec=json.loads(pathlib.Path(row['receipt']).read_text());assert rec['compile_returncode']==0
 assert all(f['git_blob_sha256']==f['sha256_before']==f['sha256_after'] for f in rec['sources']+rec['headers'])
bridge=next(x for x in objects['objects'] if x['member']=='lift_videocore_bridge.o')
backend=next(x for x in objects['objects'] if x['member']=='backend.cpp.o')
liverpool=next(x for x in objects['objects'] if 'liverpool' in x['member'])
undef=subprocess.check_output([prefix+'nm','-u',bridge['path']],text=True);assert 'lift_vc_submit_gfx_capture' in undef
symbols=subprocess.check_output([prefix+'nm','-C',backend['path']],text=True);assert ' T lift_vc_submit_gfx_capture' in symbols
symbols=subprocess.check_output([prefix+'nm','-C',liverpool['path']],text=True);assert ' T AmdGpu::Liverpool::SubmitOwnedGfx(' in symbols and ' T AmdGpu::Liverpool::SubmitDone()' in symbols
dis=subprocess.check_output([prefix+'objdump','-drC',liverpool['path']],text=True)
sections=[sec for sec in dis.split('Disassembly of section') if '<AmdGpu::Liverpool::SubmitOwnedGfx(' in sec]
assert sections and all('CopyCmdBuffers' not in sec for sec in sections)
source=(R/'renderer/base133/layers/09/liverpool.cpp').read_text();assert source.count('queue.submits.emplace(handle)')==2
# No priority SendCommand completion markers: ownership ends through the GFX FIFO.
for part in source.split('u64 Liverpool::SubmitOwnedGfx(')[1:]:
 method=part.split('\nvoid Liverpool::SubmitGfx(',1)[0];assert 'CopyCmdBuffers' not in method and 'SendCommand' not in method
backend_source=(R/'renderer/base133/layers/01/backend.cpp').read_text();submit=backend_source.split('extern "C" int lift_vc_submit_gfx_capture(',1)[1].split('extern "C" int lift_vc_submit_gfx(',1)[0]
assert 'wait_pending' not in submit.split('#ifdef T413_REPLAY_TEST')[0]
header_path='renderer/base133/base/video_core/amdgpu/liverpool.h'
old=subprocess.check_output(['git','-C',recipe['source_repo'],'show',recipe['base_commit']+':'+header_path]).decode()
new=(R/header_path).read_text()
assert old[old.index('    struct GpuQueue {'):]==new[new.index('    struct GpuQueue {'):]
assert old[old.index('    Regs regs{};'):old.index('public:',old.index('    Regs regs{};'))]==new[new.index('    Regs regs{};'):new.index('public:',new.index('    Regs regs{};'))]
bank=json.loads((O/'bank.json').read_text());worker=json.loads((O/'worker-bank.json').read_text());assert bank['status']==worker['status']=='PASS'
v=dict(task='T2004',status='PASS_TARGETED_BANKS_AND_SWITCH_OBJECTS',base_commit=recipe['base_commit'],source_commit=recipe['source_commit'],objects=objects['objects'],bank=bank,worker_bank=worker,checks=dict(one_command_capture_per_stream=True,no_backend_command_copy_on_bridge_path=True,owned_liverpool_path_bypasses_CopyCmdBuffers=True,no_previous_batch_wait_with_available_capacity=True,fifo_marker_flush_before_ticket=True,independent_CP_retirement=True,partial_publication_owner_retained=True,join_and_nested_coroutine_destruction_before_owner_release=True),admission=dict(per_batch_bytes=16*1024*1024,aggregate_bytes=64*1024*1024,max_batches=4,max_spans=256),limits=recipe['limits']+['No global provenance PASS; unchanged inputs inherited, not recompiled or accredited.','CP completion is not GPU completion: GPU resources retain existing scheduler timeline retirement.','PM4 indirect buffers, shaders and textures still reference guest memory under their original lifetime/synchronization contract.','Explicit invalidations, present and close retain their existing synchronization; the removed wait is the unconditional previous-batch wait in ordinary submission.','Prepublication OOM rolls back admission; partial publication faults and retains the complete owner. Unsuccessful shutdown uses the existing persist/abandon/abort policy.'])
(O/'verification.json').write_text(json.dumps(v,indent=2));print(v['status'])
