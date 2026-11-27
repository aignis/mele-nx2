#include "detile_env.h"
static VideoCore::TextureCache::ImageDesc make_r8_desc(VAddr addr, u32 w, u32 h, AmdGpu::TileMode mode = AmdGpu::TileMode::DisplayLinearAligned) {
        AmdGpu::Image img{};
        img.base_address = addr >> 8;
        img.data_format = u64(AmdGpu::DataFormat::Format8);
        img.num_format = u64(AmdGpu::NumberFormat::Unorm);
        img.width = w - 1;
        img.height = h - 1;
        img.pitch = w - 1;
        img.tiling_index = u64(mode);
        img.type = u64(AmdGpu::ImageType::Color2D);
        img.dst_sel_x = u64(AmdGpu::CompSwizzle::Red);
        img.dst_sel_y = u64(AmdGpu::CompSwizzle::Green);
        img.dst_sel_z = u64(AmdGpu::CompSwizzle::Blue);
        img.dst_sel_w = u64(AmdGpu::CompSwizzle::Alpha);
        Shader::ImageResource res{};
        res.is_written = false;
        return VideoCore::TextureCache::ImageDesc(img, res);
    }

#include "video_core/texture_cache/tile_manager.h"
int main(int argc, char** argv) {
 Env e;
 e.on_gpu([&] {
  auto& utility=e.rasterizer->GetBufferCache().GetUtilityBuffer(VideoCore::MemoryUsage::Stream);
  VideoCore::TileManager tm(*e.instance,*e.scheduler,utility);
  unsigned case_id=0;
  for (auto mode : {AmdGpu::TileMode::Depth2DThin64,AmdGpu::TileMode::Depth2DThin128,AmdGpu::TileMode::Depth2DThin256,AmdGpu::TileMode::Depth1DThin}) {
   for (auto wh : {std::pair{1920u,1080u},std::pair{320u,240u},std::pair{768u,512u},std::pair{128u,64u},std::pair{8u,8u}}) {
    auto info=make_r8_desc(e.arena_base,wh.first,wh.second,mode).info;
    unsigned size=info.guest_size;
    VideoCore::Buffer src(*e.instance,*e.scheduler,VideoCore::MemoryUsage::Upload,0,vk::BufferUsageFlagBits::eStorageBuffer,size);
    VideoCore::Buffer dl(*e.instance,*e.scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,size);
    for(unsigned i=0;i<size;++i)src.mapped_data[i]=u8((i*1664525u+(i>>7)*1013904223u)>>17);
    vk::Buffer first{};
    auto start=std::chrono::steady_clock::now();
    for(unsigned repeat=0;repeat<6;++repeat) {
     if(repeat==1) start=std::chrono::steady_clock::now();
     auto [buf,off]=tm.DetileImage(src.Handle(),0,info);
     if (repeat==0) {
      first=buf;
      auto [other,other_offset]=tm.DetileImage(src.Handle(),0,info);
      check(other!=buf,"scratch reused within in-flight tick");
     } else if (std::string(argv[1]).find("after")!=std::string::npos) {
      check(buf==first,"completed scratch buffer was not reused");
     }
     auto cmd=e.scheduler->CommandBuffer();
     vk::MemoryBarrier2 pre{.srcStageMask=vk::PipelineStageFlagBits2::eComputeShader,.srcAccessMask=vk::AccessFlagBits2::eShaderWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferRead};
     cmd.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&pre});
     cmd.copyBuffer(buf,dl.Handle(),vk::BufferCopy{off,0,size});
     vk::MemoryBarrier2 post{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead};
     cmd.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&post});
     e.scheduler->Finish();
    }
    auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
    std::string name=std::string(argv[1])+"/case-"+std::to_string(case_id++)+".bin";
    FILE* f=fopen(name.c_str(),"wb");check(f!=nullptr,"open");fwrite(dl.mapped_data.data(),1,size,f);fclose(f);
    printf("DETILE mode=%u w=%u h=%u pitch=%u bytes=%u ns=%lld\n",unsigned(mode),wh.first,wh.second,info.pitch,size,(long long)ns);
   }
  }
 });
 Common::Log::Flush();std::fflush(nullptr);::_exit(0);
}
