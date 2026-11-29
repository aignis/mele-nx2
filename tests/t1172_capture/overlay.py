from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2]
def generate(tree):
 def edit(n,old,new,count=None):
  p=tree/n;s=p.read_text();assert old in s,(n,old[:80]);assert count is None or s.count(old)>=count,(n,s.count(old));p.write_text(s.replace(old,new,1 if count==1 else -1))
 for p in (ROOT/'renderer/switch_videocore/diagnostics/t1172').iterdir():shutil.copyfile(p,tree/('t1172_'+p.name))
 for n in ['video_core/renderer_vulkan/vk_pipeline_cache.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp','video_core/renderer_vulkan/vk_compute_pipeline.cpp','video_core/renderer_vulkan/vk_rasterizer.cpp','video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_pipeline_common.cpp']:
  p=tree/n;p.write_text('#include "t1172_capture.h"\n'+p.read_text())
 edit('t1141_wait.h','inline uint32_t ordinal{};', 'inline uint64_t success_tick{};\ninline uint32_t ordinal{};')
 edit('t1141_wait.h','durable_success.store(key,','success_tick=tick;\n    durable_success.store(key,')
 edit('t351_host_import.h','inline Imported imported;', 'inline Imported imported;\ninline void* capture_map{};')
 edit('t351_host_import.h','imported={device,mem,b,req.size,limits.atom,true};','imported={device,mem,b,req.size,limits.atom,true};capture_map=map;')
 edit('video_core/renderer_vulkan/vk_pipeline_cache.cpp','    RegisterShaderBinary(std::move(spv), info.pgm_hash, perm_idx);', '''    const auto& effective = is_patched ? *patch : spv;
    T1172::Register((uint64_t)(VkShaderModule)module,info.pgm_hash,perm_idx,effective.data(),effective.size()*4);
    RegisterShaderBinary(std::move(spv), info.pgm_hash, perm_idx);''')
 edit('video_core/renderer_vulkan/vk_pipeline_serialization.cpp','    it_pgm.value()->InsertPermut(module, std::move(spec), perm_idx);','    T1172::Register((uint64_t)(VkShaderModule)module,it_pgm.value()->info.pgm_hash,perm_idx,spv.data(),spv.size()*4);\n    it_pgm.value()->InsertPermut(module, std::move(spec), perm_idx);')
 edit('video_core/renderer_vulkan/vk_compute_pipeline.cpp','      compute_key{compute_key_} {','      compute_key{compute_key_} {\n    T1172::RegisterPipeline(this,compute_key.value,(uint64_t)(VkShaderModule)module,info_.pgm_hash);')
 n='video_core/renderer_vulkan/vk_rasterizer.cpp'
 edit(n,'    const bool isolate = cs.pgm_hash == T1125::Target && T1125Enabled(scheduler);', '''    const auto selection=T1172::Selection();
    const bool isolate = selection.program ? cs.pgm_hash==selection.program :
                         cs.pgm_hash == T1125::Target && T1125Enabled(scheduler);''',1)
 edit(n,'    auto drain = [&](T1141::Phase phase) {','''    const bool capture=selection.program && isolate && id==selection.ordinal;
    if(capture){T1172::journal=lift_session_fatal_write;T1172::observing.store(true,std::memory_order_release);T1172::Observe("begin",id,cs.pgm_hash);}
    auto drain = [&](T1141::Phase phase) {''',1)
 edit(n,'        drain(T1141::Preparation);','''        if(capture) {
            vk::MemoryBarrier2 host{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,
                .srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,
                .dstStageMask=vk::PipelineStageFlagBits2::eHost,
                .dstAccessMask=vk::AccessFlagBits2::eHostRead};
            vk::DependencyInfo dep{.memoryBarrierCount=1,.pMemoryBarriers=&host};
            scheduler.CommandBuffer().pipelineBarrier2(dep);
            T1172::Observe("gpu_to_host_barrier");
        }
        drain(T1141::Preparation);
        if(capture) {
            auto fail=[] {t33_fatal("T1172 capture",-1);std::abort();};
            T1172::Snapshot snap; snap.ordinal=id;snap.program=cs.pgm_hash;snap.tick=T1141::success_tick;
            {std::lock_guard lock(T1172::mutex);
             auto p=T1172::pipelines.find(pipeline);
             if(T1172::overflow || p==T1172::pipelines.end())fail();
             auto m=T1172::modules.find(p->second.module);
             if(m==T1172::modules.end() || m->second.program!=cs.pgm_hash)fail();
             snap.key=p->second.key;snap.module=p->second.module;snap.variant=m->second.variant;snap.spv=m->second.spv;}
            auto copy=[](auto& out,const auto& object){auto* p=(const unsigned char*)&object;out.assign(p,p+sizeof(object));};
            copy(snap.push,push_data);copy(snap.regs,cs_program);copy(snap.profile,pipeline_cache.GetProfile());
            snap.ud6=push_data.ud_regs[6];snap.groups[0]=cs_program.dim_x;snap.groups[1]=cs_program.dim_y;snap.groups[2]=cs_program.dim_z;
            snap.cpu_base=(uint64_t)T351::capture_map;
            for(size_t i=0;i<buffer_infos.size();++i) {
                const auto& b=buffer_infos[i];const auto& w=set_writes[i];
                if(w.descriptorCount!=1 || w.dstBinding!=i || w.pBufferInfo!=&buffer_infos[i])fail();
                snap.bindings.push_back({(uint64_t)(VkBuffer)b.buffer,b.offset,b.range,w.dstBinding,push_data.buf_offsets[i],uint64_t(w.descriptorType)});
            }
            std::vector<std::vector<unsigned char>> bytes;
            if(!T351::capture_map || !T1172::ReadInputs(snap,T351::imported.size,
                [&](uint64_t a,uint64_t n){bool ok=T351::Sync(a,n,false);T1172::Observe("invalidate",a,ok);return ok;},
                [&](uint64_t a,void* p,size_t n){std::memcpy(p,(unsigned char*)T351::capture_map+a,n);return true;},bytes))fail();
            if(!lift_session_directory || !lift_session_build || !lift_session_run ||
               !T1172::Persist(lift_session_directory(),lift_session_build(),lift_session_run(),snap,bytes))fail();
            T1172::Observe("inputs_durable",id,snap.tick);
        }''',1)
 edit(n,'    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);','    T1172::Observe("dispatch_direct",cs.pgm_hash,id);\n    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);',1)
 edit(n,'    if (isolate) drain(T1141::Dispatch);','    if (isolate) drain(T1141::Dispatch);\n    if(capture){T1172::Observe("dispatch_wait_success",id);T1172::observing.store(false,std::memory_order_release);}',1)
 n='video_core/renderer_vulkan/vk_scheduler.cpp'
 for old,new in [
 ('        pending_ops.front().callback();','        T1172::Observe("callback_enter",pending_ops.front().gpu_tick);\n        pending_ops.front().callback();\n        T1172::Observe("callback_return",pending_ops.front().gpu_tick);'),
 ('        op.callback();','        T1172::Observe("priority_callback_enter",op.gpu_tick);\n        op.callback();\n        T1172::Observe("priority_callback_return",op.gpu_tick);'),
 ('    EndTimestamp(this, signal_value);','    T1172::Observe("end_timestamp",signal_value);\n    EndTimestamp(this, signal_value);'),
 ('    T514::Checkpoint(current_cmdbuf);','    T1172::Observe("checkpoint",signal_value);\n    T514::Checkpoint(current_cmdbuf);'),
 ('    BeginTimestamp(this);','    T1172::Observe("begin_timestamp");\n    BeginTimestamp(this);'),
 ('    T1076Emit(s, op);','    T1172::Observe("breadcrumb_barriers_fill",op.kind,op.cs);\n    T1076Emit(s, op);'),
 ('    t33_submit(signal_value,T32::in_drain);','    T1172::Observe("submit_enter",signal_value);\n    t33_submit(signal_value,T32::in_drain);'),
 ('    if(T577_ENABLE && submit_result==vk::Result::eSuccess) {','    T1172::Observe("submit_return",signal_value,uint64_t(int32_t(submit_result)));\n    if(T577_ENABLE && submit_result==vk::Result::eSuccess) {')]:edit(n,old,new)

 # Actual raw Vulkan timestamp calls (the surrounding branches decide activation).
 p=tree/'video_core/renderer_vulkan/vk_scheduler.cpp';lines=p.read_text().splitlines();out=[]
 for line in lines:
  if 'VULKAN_HPP_DEFAULT_DISPATCHER.vkCmd' in line and 'vkCmdSetEvent' not in line:
   name=line.split('VULKAN_HPP_DEFAULT_DISPATCHER.')[1].split('(')[0]
   out.append(' '* (len(line)-len(line.lstrip()))+'T1172::Observe("'+name+'");')
  out.append(line)
 p.write_text('\n'.join(out)+'\n')
 edit('video_core/renderer_vulkan/vk_scheduler.cpp','    auto* w=ring.progress;','    T1172::Observe("progress_mark_path",uint64_t(T577::state.load()),uint64_t(T577::fatal.load()));\n    auto* w=ring.progress;')
 n='video_core/renderer_vulkan/vk_pipeline_common.cpp'
 for old,label in [('        cmdbuf.pipelineBarrier2(dependencies);','descriptor_barriers'),('    cmdbuf.pushConstants(','push_constants'),('        cmdbuf.pushDescriptorSetKHR(','push_descriptors'),('    cmdbuf.bindDescriptorSets(','bind_descriptor_sets')]:
  p=tree/n;t=p.read_text();assert old in t;t=t.replace(old,'    T1172::Observe("'+label+'");\n'+old);p.write_text(t)
