# E3 missing coverage producers; observer-only, no class layout or victim-policy changes.
from pathlib import Path
import shutil

def apply(upstream,root,save,switch):
 project=Path(__file__).resolve().parents[1]
 shutil.copy2(project/'renderer/switch_videocore/include/t8_gc_coverage.h',root/'include/t8_gc_coverage.h')
 def read(rel):
  path=root/('src' if rel.endswith('.cpp') else 'include')/rel
  return path.read_text() if path.exists() else (upstream/'src'/rel).read_text()
 def put(rel,text):
  save(rel,'#include "t8_gc_coverage.h"\n'+text)
 def replace(text,old,new):
  if old not in text:raise RuntimeError('coverage anchor missing: '+repr(old[:100]))
  return text.replace(old,new)
 rel='video_core/buffer_cache/buffer_cache.cpp';text=read(rel)
 text=replace(text,'        create_evt.dedicated = 0;','        create_evt.dedicated = T8::Coverage::allocation_info(new_buffer_ref.buffer.allocator, new_buffer_ref.buffer.allocation).dedicatedMemory ? 1 : 0;')
 text=replace(text,'    auto& sample = t8_submit_work;','    T8::Coverage::last_gc_submit.store(gc_tick, std::memory_order_relaxed);\n    auto& sample = t8_submit_work;')
 text=replace(text,'        for (auto& bytes : sample.age_bytes) bytes = 0;', '        T8::Coverage::CleanAge recent{gc_tick,sample.age_threshold,{},{}};\n        for (auto& bytes : sample.age_bytes) bytes = 0;')
 text=replace(text,'            if (age >= sample.age_threshold && !b.is_picked && !b.dma_exposed &&', '            const bool clean = !b.is_picked && !b.dma_exposed &&')
 text=replace(text,'                !texture_cache.HasGpuModifiedImageInRegion(b.CpuAddr(), b.SizeBytes())) {', '''                !texture_cache.HasGpuModifiedImageInRegion(b.CpuAddr(), b.SizeBytes());
            if (clean && age < sample.age_threshold) {
                recent.bytes[bucket] += b.SizeBytes();++recent.count[bucket];
            }
            if (clean && age >= sample.age_threshold) {''')
 text=replace(text,'                ++sample.eligible_clean_count;\n            }\n        });','                ++sample.eligible_clean_count;\n            }\n        });\n        T8::Coverage::emit(22,recent);')
 # Capture pre-existing DMA state before the persistent mark is overwritten.
 text=replace(text,'        if (!buffer.dma_exposed) {','''        T8::Coverage::DmaBuffer exposure{T8::Coverage::exposure_id,T8::Coverage::exposure_pipeline,buffer.trace_id,buffer.trace_gen,buffer.SizeBytes(),!buffer.dma_exposed};
        T8::Coverage::emit(23,exposure);
        if (!buffer.dma_exposed) {''')
 # Move BUFFER_DESTROY emission to after slot erase, when UniqueBuffer reset returned.
 text=replace(text,'    scheduler.DeferOperation([this, buffer_id] {\n#ifdef T8_GC_PREVENTIVE', '''#ifdef T8_GC_PREVENTIVE
    const auto retire_submit = gc_tick;
    const auto retire_gc = slot_buffers[buffer_id].trace_destroy_cause == 0 ? t8_trace_next_gc : 0;
#endif
    scheduler.DeferOperation([this, buffer_id
#ifdef T8_GC_PREVENTIVE
        , retire_submit, retire_gc
#endif
    ] {
#ifdef T8_GC_PREVENTIVE''')
 text=replace(text,'        T8TraceEmit(T8_KIND_BUF_DESTROY, gc_tick, destroy_evt);\n#endif\n        slot_buffers.erase(buffer_id);', '''        const auto info = T8::Coverage::allocation_info(doomed.buffer.allocator,doomed.buffer.allocation);
        T8::Coverage::Release released{destroy_evt.id,destroy_evt.gen,retire_gc,retire_submit,destroy_evt.cause,info.allocationInfo.size,info.blockSize,T8::Coverage::bits(info.allocationInfo.deviceMemory),info.dedicatedMemory};
#endif
        slot_buffers.erase(buffer_id);
#ifdef T8_GC_PREVENTIVE
        T8TraceEmit(T8_KIND_BUF_DESTROY, gc_tick, destroy_evt);
        T8::Coverage::emit(16,released);
#endif''')
 put(rel,text)
 rel='video_core/texture_cache/image.cpp';text=read(rel)
 text=replace(text,'        vmaDestroyImage(allocator, image, allocation);','''#ifdef T8_GC_PREVENTIVE
        const auto released=T8::Coverage::image_info(*this);
#endif
        vmaDestroyImage(allocator, image, allocation);
#ifdef T8_GC_PREVENTIVE
        T8::Coverage::emit(18,released);
#endif''')
 text=replace(text,'    image = vk::Image{unsafe_image};','''    image = vk::Image{unsafe_image};
#ifdef T8_GC_PREVENTIVE
    T8::Coverage::emit(17,T8::Coverage::image_info(*this));
#endif''')
 text=replace(text,'    backing->image.Create(image_ci);','''    backing->image.Create(image_ci);
#ifdef T8_GC_PREVENTIVE
    T8::Coverage::texture(*this,0);
#endif''')
 text=replace(text,'        new_backing->image.Create(new_image_ci);','''        new_backing->image.Create(new_image_ci);
#ifdef T8_GC_PREVENTIVE
        auto *prior=backing;backing=new_backing;
        T8::Coverage::texture(*this,3);backing=prior;
#endif''')
 text=replace(text,'Image::~Image() = default;','''Image::~Image() {
#ifdef T8_GC_PREVENTIVE
    if(backing && !backing_images.empty())T8::Coverage::texture(*this,2);
#endif
}''')
 put(rel,text)
 rel='video_core/texture_cache/texture_cache.cpp';text=read(rel)
 # Record logical deletion before enqueue; image GC context is derived from exact callsite.
 text=replace(text,'    Image& image = slot_images[image_id];\n    ASSERT_MSG(!image.IsTracked()', '''    Image& image = slot_images[image_id];
#ifdef T8_GC_PREVENTIVE
    T8::Coverage::texture(image,1);
#endif
    ASSERT_MSG(!image.IsTracked()''')
 # Explicit GC retirement state immediately before FreeImage in image collector.
 text=replace(text,'        FreeImage(image_id);\n        if (total_used_memory < critical_gc_memory)', '''#ifdef T8_GC_PREVENTIVE
        T8::Coverage::texture(image,4,0);
#endif
        FreeImage(image_id);
        if (total_used_memory < critical_gc_memory)''')
 for role in ['render_target','depth_target']:
  anchor='    image.usage.'+role+' = 1u;'
  text=replace(text,anchor,anchor+'\n#ifdef T8_GC_PREVENTIVE\n    T8::Coverage::texture(image,5);\n#endif')
 put(rel,text)
 rel='video_core/renderer_vulkan/vk_rasterizer.cpp';text=read(rel)
 text=replace(text,'    if (uses_dma) {\n        // We only use fault buffer for DMA right now.', '''#ifdef T8_GC_PREVENTIVE
    T8::Coverage::ExposureScope exposure(T8::Coverage::bits(static_cast<VkPipeline>(pipeline->Handle())),uses_dma);
#endif
    if (uses_dma) {
        // We only use fault buffer for DMA right now.''')
 text=replace(text,'            buffer_cache.SynchronizeBuffersInRange(range.lower(), range.upper() - range.lower());','''#ifdef T8_GC_PREVENTIVE
            exposure.range(range.upper()-range.lower());
#endif
            buffer_cache.SynchronizeBuffersInRange(range.lower(), range.upper() - range.lower());''')
 for anchor,expr in [('            image.usage.texture |= !is_storage;','image'),('        image->usage.render_target = 1u;','*image'),('        image.usage.depth_target = true;','image')]:
  text=replace(text,anchor,anchor+'\n#ifdef T8_GC_PREVENTIVE\n        T8::Coverage::texture('+expr+',5);\n#endif')
 put(rel,text)
 for rel in ['video_core/renderer_vulkan/vk_compute_pipeline.cpp','video_core/renderer_vulkan/vk_graphics_pipeline.cpp']:
  text=read(rel);text=replace(text,'    pipeline = std::move(pipe);','''    pipeline = std::move(pipe);
#ifdef T8_GC_PREVENTIVE
    T8::Coverage::pipeline(*this,0);
#endif''');put(rel,text)
 rel='video_core/renderer_vulkan/vk_pipeline_common.cpp';text=read(rel)
 text=replace(text,'Pipeline::~Pipeline() = default;','''Pipeline::~Pipeline() {
#ifdef T8_GC_PREVENTIVE
    if(pipeline) {
        T8::Coverage::Pipeline event{T8::Coverage::bits(static_cast<VkPipeline>(Handle())),2,IsCompute(),UINT32_MAX,0};
        pipeline.reset();T8::Coverage::emit(20,event);
    }
#endif
}''');put(rel,text)
 rel='video_core/renderer_vulkan/vk_presenter.h';text=read(rel)
 text=replace(text,'        image.usage.vo_surface = 1u;','''        image.usage.vo_surface = 1u;
#ifdef T8_GC_PREVENTIVE
        T8::Coverage::texture(image,5);
#endif''');put(rel,text)
