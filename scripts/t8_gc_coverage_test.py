"""Known real VMA/image/pipeline observer cases; no E1 fixtures edited."""
import os,runpy
from pathlib import Path

def stage_test_hooks(root):
 for rel,friend in [("video_core/renderer_vulkan/vk_rasterizer.h","    friend void T8CoverageBind(Rasterizer&, const Pipeline*);"),("video_core/texture_cache/texture_cache.h","    friend void T8CoverageImageGc(TextureCache&);")]:
  p=root/"include"/rel;text=p.read_text();text=text.replace('private:',friend+'\nprivate:',1);p.write_text(text)
 p=root/"src/video_core/renderer_vulkan/vk_rasterizer.cpp"
 p.write_text(p.read_text()+"""
#ifdef T8_BUFFER_GC_HOST_TEST
namespace Vulkan { void T8CoverageBind(Rasterizer& r,const Pipeline* pipeline) {
 if(!r.BindResources(pipeline))std::abort();r.ResetBindings();
} }
#endif
""")
 p=root/"src/video_core/texture_cache/texture_cache.cpp"
 p.write_text(p.read_text()+"""
#ifdef T8_BUFFER_GC_HOST_TEST
namespace VideoCore { void T8CoverageImageGc(TextureCache& c) {
 const auto old_tick=c.gc_tick;const auto old_trigger=c.trigger_gc_memory;
 c.gc_tick=1000;c.trigger_gc_memory=0;c.GarbageCollectImages();
 c.gc_tick=old_tick;c.trigger_gc_memory=old_trigger;
} }
#endif
""")

def augment_coverage(text):
 includes="""
#include <array>
#include "shader_recompiler/info.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "video_core/renderer_vulkan/vk_pipeline_cache.h"
#include "video_core/renderer_vulkan/vk_resource_pool.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"
#include "video_core/texture_cache/texture_cache.h"
#include "t8_gc_coverage.h"
namespace Vulkan { void T8CoverageBind(Rasterizer&,const Pipeline*); }
namespace VideoCore { void T8CoverageImageGc(TextureCache&); }
"""
 text=includes+text
 anchor='    liverpool.SendCommand<true>([&] {\n        // Case C:'
 fixture="""    liverpool.SendCommand<true>([&] {
        // Real cached buffer: dedicated must be the observed VMA value.
        std::memset(reinterpret_cast<void*>(addr_dma),0x44,kBuf);
        auto [known,offset]=buffer_cache.ObtainBuffer(addr_dma,kBuf,false);
        auto dedicated=T8::Coverage::allocation_info(known->buffer.allocator,known->buffer.allocation);
        check(dedicated.dedicatedMemory==VK_TRUE,"known BDA dedicated allocation");
        // Real compute pipelines; metadata intentionally chooses uses_dma false/true.
        // BindResources is productive; no shader dispatch or synthetic DMA write.
        const auto module=Vulkan::Compile("#version 450\\nlayout(local_size_x=1) in;void main(){}",vk::ShaderStageFlagBits::eCompute,instance.GetDevice());
        const std::array<vk::DescriptorPoolSize,1> pools{{{vk::DescriptorType::eStorageBuffer,32}}};
        Vulkan::DescriptorHeap heap(instance,scheduler.GetMasterSemaphore(),pools);
        for(unsigned dma=0;dma<2;dma++) {
            Shader::Info info{};info.stage=Shader::Stage::Compute;info.l_stage=Shader::LogicalStage::Compute;info.pgm_hash=0xc0de100+dma;info.uses_dma=dma;
            Vulkan::ComputePipeline::SerializationSupport support{};
            Vulkan::ComputePipeline pipeline(instance,scheduler,heap,rasterizer.GetPipelineCache().GetProfile(),{},Vulkan::ComputePipelineKey{info.pgm_hash},info,module,support,false);
            Vulkan::T8CoverageBind(rasterizer,&pipeline);
        }
        instance.GetDevice().destroyShaderModule(module);
        check(known->dma_exposed,"productive DMA exposure observed");
        // Known real image/texture lifecycle, including image GC deferred freeing.
        auto& textures=rasterizer.GetTextureCache();
        TextureCache::ImageDesc desc{};desc.type=TextureCache::BindingType::RenderTarget;
        desc.info.type=AmdGpu::ImageType::Color2D;desc.info.pixel_format=vk::Format::eR8G8B8A8Unorm;
        desc.info.size={128,128,1};desc.info.pitch=128;desc.info.num_bits=32;
        desc.info.guest_address=kArenaBase+0x1e00000;desc.info.guest_size=65536;
        desc.info.mips_layout[0]={65536,128,128,0};
        const auto image_id=textures.FindImage(desc);
        (void)textures.FindRenderTarget(image_id,desc);
        VideoCore::T8CoverageImageGc(textures);
        scheduler.DrainAllDownloadOperations();
        std::fprintf(stderr,"T8_COVERAGE_KNOWN_PASS\\n");
        // Case C:"""
 assert text.count(anchor)==1
 return text.replace(anchor,fixture)

if __name__=='__main__':
 os.environ['T8_LRU_STOP_TEST']='1';os.environ['T8_COVERAGE_TEST']='1'
 runpy.run_path(str(Path(__file__).with_name('t8_gc_submit_test.py')),run_name='__main__')
