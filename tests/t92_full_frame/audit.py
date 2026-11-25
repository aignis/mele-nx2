from pathlib import Path
import json,hashlib,re,sys,shutil
bank=Path(sys.argv[1]);rd=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
log=(rd/'replay.log').read_text();rows=[dict(dispatch=int(d),shader_hash=h,phase=ph,command_buffer=c,tick=int(t)) for d,h,ph,c,t in re.findall(r'T92_CMD d=(\d+) hash=([0-9a-f]+) phase=([a-z-]+) cmd=([0-9a-f]+) tick=(\d+)',log)]
assert len(rows)==90
selected=[x for x in rows if x['dispatch']==10];assert len(selected)==5 and len({x['tick'] for x in selected})==len({x['command_buffer'] for x in selected})==1
# A reused VkCommandBuffer handle alone is insufficient; validate the submission tick.
assert len({x['tick'] for x in rows if x['dispatch']==12})>1
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original=Path('/home/icasula/e3-t77-bank-20261125a/stages-001/present-0.rgba');assert (rd/'present-0.rgba').read_bytes()==original.read_bytes()
shutil.copy2(rd/'present-0.png',bank/'png/control-restored.png')
root=Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core');frozen=Path('/home/icasula/e3-t62-bank-20261125c/src/video_core/renderer_vulkan/vk_rasterizer.cpp')
s=frozen.read_text();start=s.index('void Rasterizer::DispatchDirect()');end=s.index('void Rasterizer::DispatchIndirect',start);body=s[start:end];a=body.index('    scheduler.EndRendering();');b=body.index('    DebugState.IncDispatch();');window=body[a:b]
assert all(term not in window for term in ['.Finish(','.Flush(','.Wait('])
common=(root/'renderer_vulkan/vk_pipeline_common.cpp').read_text();a=common.index('void Pipeline::BindResources');b=common.index('std::string Pipeline::GetDebugString',a);assert all(term not in common[a:b] for term in ['scheduler.Finish(', 'scheduler.Flush(', 'scheduler.Wait('])
stream=(root/'buffer_cache/buffer.cpp').read_text();scheduler_path=Path('/home/icasula/e3-t62-bank-20261125c/src/video_core/renderer_vulkan/vk_scheduler.cpp');wait=scheduler_path.read_text();assert 'scheduler->Wait(watch.tick)' in stream and 'if (tick >= master_semaphore.CurrentTick())' in wait
paths=[frozen,root/'renderer_vulkan/vk_pipeline_common.cpp',scheduler_path,root/'renderer_vulkan/vk_resource_pool.cpp',root/'buffer_cache/buffer.cpp',root/'buffer_cache/buffer_cache.h']
r={'trace':rows,'d10_tick_changes':0,'d10_handle_changes':0,'general_stream_wrap_wait_path_exists':True,'general_path_observed_in_this_d10':False,'source_sha256':{str(p):sha(p) for p in paths},'restored_RGBA_sha256':sha(rd/'present-0.rgba'),'restored_PNG':str(bank/'png/control-restored.png'),'restored_PNG_sha256':sha(bank/'png/control-restored.png'),'trace_binary_sha256':sha(bank/'replay'),'QEMU_runs':0}
(out/'route.json').write_text(json.dumps(r,indent=2)+'\n');print('T92_ROUTE_PASS',selected)
