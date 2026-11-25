from pathlib import Path
import subprocess,sys,json,os,re
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a');cmds=json.loads((base/'commands.json').read_text());s=(base/'stages-rasterizer.cpp').read_text()
extra='\n    {\n    unsigned ed=999,es=0,ep=0,ek=0;\n    if(const char* opt=std::getenv("T89_EXTRA"))std::sscanf(opt,"%u,%u,%u,%u",&ed,&es,&ep,&ek);\n    if(ed==T89_ORD && ep==T89_POST){\n      const auto& stage=pipeline->GetStage(Shader::LogicalStage::Compute);\n      const auto v=stage.buffers.at(es).GetSharp(stage);const auto size=v.GetSize();\n      const auto [buf,off]=buffer_cache.ObtainBuffer(v.base_address,size,false,false);\n      std::fprintf(stderr,"T89_OBTAIN d=%u slot=%u guest=%llx size=%llu offset=%llu kind=%u\\n",ed,es,(unsigned long long)v.base_address,(unsigned long long)size,(unsigned long long)off,ek);\n      if(ek>=2){\n        VideoCore::Buffer dl(instance,scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,size);\n        scheduler.EndRendering();auto cb=scheduler.CommandBuffer();\n        if(auto barrier=buf->GetBarrier(vk::AccessFlagBits2::eTransferRead,vk::PipelineStageFlagBits2::eTransfer))cb.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&*barrier});\n        auto info=buffer_infos.at(es);\n        cb.copyBuffer(es==0?info.buffer:buf->Handle(),dl.Handle(),vk::BufferCopy{es==0?info.offset:off,0,size});\n        const vk::BufferMemoryBarrier2 host{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=dl.Handle(),.offset=0,.size=size};\n        cb.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&host});scheduler.Finish();\n      }\n    }\n    }\n'

fingerprint=r"""
      auto trace_stream=[&](const char* tag){auto& stream=buffer_cache.GetUtilityBuffer(VideoCore::MemoryUsage::Stream);for(size_t bi=0;bi<buffer_infos.size();bi++){auto inf=buffer_infos[bi];if(inf.buffer!=stream.Handle()||inf.range>2048||inf.offset+inf.range>stream.mapped_data.size())continue;auto* bytes=stream.mapped_data.data()+inf.offset;uint64_t hash=14695981039346656037ULL;for(size_t k=0;k<inf.range;k++)hash=(hash^bytes[k])*1099511628211ULL;std::fprintf(stderr,"T89_STREAM %s d=%u slot=%zu offset=%llu size=%llu hash=%016llx head=",tag,ed,bi,(unsigned long long)inf.offset,(unsigned long long)inf.range,(unsigned long long)hash);for(size_t k=0;k<std::min<size_t>(inf.range,64);k+=4){u32 word;std::memcpy(&word,bytes+k,4);std::fprintf(stderr,"%08x,",word);}std::fprintf(stderr,"\n");}};
      trace_stream("before");
      if(ek==0||ek==3){if(ek==3)scheduler.Finish();trace_stream("finish-only");}else{
"""
extra=extra.replace('      const auto [buf,off]',fingerprint+'      const auto [buf,off]')
extra=extra.replace('      std::fprintf(stderr,"T89_OBTAIN','      trace_stream("after-obtain");\n      std::fprintf(stderr,"T89_OBTAIN')
extra=extra.replace('scheduler.Finish();\n      }','scheduler.Finish();trace_stream("after-finish");\n      }\n      }')
measure='\n    if(din==10 && std::getenv("T89_MEASURE")){\n      const auto& stage=pipeline->GetStage(Shader::LogicalStage::Compute);\n      for(size_t i=0;i<stage.images.size() && i<image_bindings.size();i++)if(image_bindings[i].first){\n       auto& im=texture_cache.GetImage(image_bindings[i].first);char name[128];std::snprintf(name,sizeof(name),"d10-T89_POINT-image%zu-%llx",i,(unsigned long long)im.info.guest_address);auto saved=im.backing->state;bink_dump_image(instance,scheduler,im,name);im.Transit(saved.layout,saved.access_mask,{},scheduler.CommandBuffer());scheduler.Finish();\n      }\n    }\n'
needle='    static unsigned inputOrdinal=0;unsigned din=inputOrdinal++;';assert s.count(needle)==4
s=s.replace(needle,needle+measure.replace('T89_POINT','pre-extra')+'if(din==10 && std::getenv("T89_MEASURE")){if(!BindResources(pipeline))std::abort();}'+extra.replace('T89_ORD','din').replace('T89_POST','0'))
s,count=re.subn(r'(static unsigned ordinal=0;.*?)(    ResetBindings\(\);)',lambda m:m[1]+extra.replace('T89_ORD','n').replace('T89_POST','1')+m[2],s,flags=re.S);assert count==4

queued=r"""
namespace {
struct T89Pending {std::unique_ptr<VideoCore::Buffer> buffer;std::string path;size_t bytes;};
static std::vector<T89Pending> t89_pending;
static void t89_queue(const Vulkan::Instance& instance,Vulkan::Scheduler& scheduler,VideoCore::Image& img,const char* tag){
 auto saved=img.backing->state;u32 w=img.info.size.width,h=img.info.size.height;u32 bpp=std::max(1u,img.info.num_bits/8u);size_t size=size_t(w)*h*bpp;
 auto dl=std::make_unique<VideoCore::Buffer>(instance,scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,size);
 scheduler.EndRendering();auto cb=scheduler.CommandBuffer();img.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cb);
 vk::BufferImageCopy region{.bufferOffset=0,.bufferRowLength=w,.bufferImageHeight=h,.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageOffset={0,0,0},.imageExtent={w,h,1}};
 cb.copyImageToBuffer(img.GetImage(),vk::ImageLayout::eTransferSrcOptimal,dl->Handle(),region);
 const vk::BufferMemoryBarrier2 host{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=dl->Handle(),.offset=0,.size=size};cb.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&host});
 img.Transit(saved.layout,saved.access_mask,{},cb);t89_pending.push_back({std::move(dl),std::string(tag)+".bin",size});
}
static void t89_write_pending(){for(auto& p:t89_pending){std::ofstream f(p.path,std::ios::binary);f.write(reinterpret_cast<const char*>(p.buffer->mapped_data.data()),p.bytes);}t89_pending.clear();}
}
"""
s=s.replace('namespace Vulkan {',queued+'\nnamespace Vulkan {')
pre=r"""
 if(din==10 && std::getenv("T89_QUEUED")){const auto& stage=pipeline->GetStage(Shader::LogicalStage::Compute);for(size_t i=0;i<stage.images.size() && i<image_bindings.size();i++)if(image_bindings[i].first){auto& im=texture_cache.GetImage(image_bindings[i].first);char name[128];std::snprintf(name,sizeof(name),"d10-queued-before-image%zu-%llx",i,(unsigned long long)im.info.guest_address);t89_queue(instance,scheduler,im,name);}}
"""
s=s.replace(needle,needle+pre)
s,count=re.subn(r'(static unsigned ordinal=0;.*?)(    ResetBindings\(\);)',lambda m:m[1]+'if(n==10)t89_write_pending();'+m[2],s,flags=re.S);assert count==4
(bank/'rasterizer.cpp').write_text(s)
c=cmds[0]['command'].copy();c[c.index('-c')+1]=str(bank/'rasterizer.cpp');c[c.index('-o')+1]=str(bank/'rasterizer.o')
link=cmds[1]['command'].copy();link=[str(bank/'rasterizer.o') if x==str(base/'stages-rasterizer.o') else x for x in link];link[link.index('-o')+1]=str(bank/'replay')
for label,cmd in [('compile',c),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f)
 assert not r.returncode,label
(bank/'commands.json').write_text(json.dumps([c,link],indent=2))
