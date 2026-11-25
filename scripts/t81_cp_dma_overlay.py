"""Opt-in f952/T37 overlay: memory-to-memory DMA only. No global activation."""
from pathlib import Path
import sys
source=Path(sys.argv[1]);up=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=False)
cp=(source/'src/video_core/amdgpu/liverpool.cpp').read_text()
cp='#include "t8_cp_dma_write.h"\n'+cp
# Guard each actual CopyBuffer memory->memory call, leaving GDS paths untouched.
for old,yield_op in [('                    rasterizer->CopyBuffer(dma_data->DstAddress<VAddr>(),\n                                           dma_data->SrcAddress<VAddr>(), dma_data->NumBytes(),\n                                           false, false);','YIELD_GFX()'),('                    rasterizer->CopyBuffer(dst_addr, src_addr, num_bytes, false, false);','YIELD_ASC(vqid)')]:
 assert cp.count(old) in (1,2)
 args=('dma_data->DstAddress<VAddr>(), dma_data->SrcAddress<VAddr>(), dma_data->NumBytes()' if 'DstAddress' in old else 'dst_addr, src_addr, num_bytes')
 new='auto dma_write=std::make_shared<T8::CpDmaWrite>('+args+');\n                    while(!dma_write->TryEnter()){'+yield_op+';}\n                    rasterizer->CopyBufferDma(dma_write);\n                    while(!dma_write->Done()){'+yield_op+';}'
 cp=cp.replace(old,new)
header_path=Path(sys.argv[4]) if len(sys.argv)>4 else source/'include/video_core/renderer_vulkan/vk_rasterizer.h'
if not header_path.exists():header_path=up/'src/video_core/renderer_vulkan/vk_rasterizer.h'
header=header_path.read_text();needle='    void CopyBuffer(VAddr dst, VAddr src, u32 num_bytes, bool dst_gds, bool src_gds);';assert needle in header
header='#include "t8_cp_dma_write.h"\n'+header.replace(needle,needle+'\n    void CopyBufferDma(std::shared_ptr<T8::CpDmaWrite> write);')
rc=(source/'src/video_core/renderer_vulkan/vk_rasterizer.cpp').read_text();needle='void Rasterizer::CopyBuffer(VAddr';i=rc.index(needle)
addition='void Rasterizer::CopyBufferDma(std::shared_ptr<T8::CpDmaWrite> write) {\n    buffer_cache.CopyBuffer(write->dst,write->src,write->bytes,false,false);\n#ifdef T81_DMA_TEST\n    extern void t81_before_dma_submit(Vulkan::Scheduler&);\n    t81_before_dma_submit(scheduler);\n#endif\n    scheduler.DeferPriorityOperation([write=std::move(write)]{write->Retire();});\n    scheduler.Flush();\n}\n\n'
rc=rc.replace(needle,addition+needle)
for rel,text in [('src/video_core/amdgpu/liverpool.cpp',cp),('src/video_core/renderer_vulkan/vk_rasterizer.cpp',rc),('include/video_core/renderer_vulkan/vk_rasterizer.h',header)]:
 p=out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
