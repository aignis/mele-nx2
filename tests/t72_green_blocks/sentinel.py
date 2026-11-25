
from pathlib import Path
import subprocess,json,os,sys,hashlib
root=Path(sys.argv[1]);base=Path('/home/icasula/e3-t62-bank-20261125c');commands=json.loads((base/'commands.json').read_text());results=[]
compile=next(x['command'] for x in commands if '-c' in x['command'] and any('vk_rasterizer.cpp' in c for c in x['command']))
link=next(x['command'] for x in commands if '-o' in x['command'] and str(base/'native/replay-09') in x['command'])
source=(base/'src/video_core/renderer_vulkan/vk_rasterizer.cpp').read_text()
helper='static void bink_dump_image(const Vulkan::Instance& instance, Vulkan::Scheduler& scheduler,\n                            VideoCore::Image& img, const char* tag) {\n    const u32 w = img.info.size.width;\n    const u32 h = img.info.size.height;\n    const u32 bpp = std::max(1u, img.info.num_bits / 8u);\n    const u64 sz = u64(w) * h * bpp;\n    if (!sz || sz > 32 * 1024 * 1024) return;\n    VideoCore::Buffer dl(instance, scheduler, VideoCore::MemoryUsage::Download, 0,\n                         vk::BufferUsageFlagBits::eTransferDst, sz);\n    scheduler.EndRendering();\n    auto cmd = scheduler.CommandBuffer();\n    img.Transit(vk::ImageLayout::eTransferSrcOptimal, vk::AccessFlagBits2::eTransferRead, {}, cmd);\n    vk::BufferImageCopy region{\n        .bufferOffset = 0,\n        .bufferRowLength = w,\n        .bufferImageHeight = h,\n        .imageSubresource = {vk::ImageAspectFlagBits::eColor, 0, 0, 1},\n        .imageOffset = {0, 0, 0},\n        .imageExtent = {w, h, 1},\n    };\n    cmd.copyImageToBuffer(img.GetImage(), vk::ImageLayout::eTransferSrcOptimal, dl.Handle(), region);\n    const vk::BufferMemoryBarrier2 post{\n        .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,\n        .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,\n        .dstStageMask = vk::PipelineStageFlagBits2::eHost,\n        .dstAccessMask = vk::AccessFlagBits2::eHostRead,\n        .buffer = dl.Handle(),\n        .offset = 0,\n        .size = sz,\n    };\n    cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &post});\n    scheduler.Flush();\n    scheduler.Finish();\n    const u8* ptr = dl.mapped_data.data();\n    u64 nz = 0, eq0 = 0;\n    u32 mn = 255, mx = 0;\n    for (u64 i = 0; i < sz; ++i) {\n        u8 v = ptr[i];\n        if (v) ++nz; else ++eq0;\n        if (v < mn) mn = v;\n        if (v > mx) mx = v;\n    }\n    std::fprintf(stderr, "BINK_DUMP %s addr=0x%llx %ux%u bpp=%u fmt=%u tile=%u nz=%llu/%llu (zero=%.1f%%) min=%u max=%u\\n",\n                 tag, (unsigned long long)img.info.guest_address, w, h, bpp,\n                 unsigned(img.info.pixel_format), unsigned(img.info.tile_mode),\n                 (unsigned long long)nz, (unsigned long long)sz, 100.0 * double(eq0) / double(sz), mn, mx);\n    std::string path = std::string("./") + tag + ".bin";\n    std::ofstream f(path, std::ios::binary);\n    f.write(reinterpret_cast<const char*>(ptr), sz);\n}'
source='#include <fstream>'+chr(10)+source
source=source.replace('namespace Vulkan {','namespace { '+helper+' }'+chr(10)+'namespace Vulkan {')
needle='    DebugState.IncDispatch();'+chr(10)+chr(10)+'    ResetBindings();'
assert source.count(needle)==4
replacement=r'''
    DebugState.IncDispatch();
    const auto& diagnostic_cs=pipeline->GetStage(Shader::LogicalStage::Compute);
    static unsigned ordinal=0;unsigned n=ordinal++;
    std::fprintf(stderr,"T72_DISPATCH n=%u hash=%llx shader=%llx groups=%u,%u,%u\n",n,(unsigned long long)diagnostic_cs.pgm_hash,(unsigned long long)cs_program.Address(),cs_program.dim_x,cs_program.dim_y,cs_program.dim_z);
    scheduler.EndRendering();scheduler.Finish();
    for(size_t i=0;i<diagnostic_cs.images.size() && i<image_bindings.size();i++){
      if(diagnostic_cs.images[i].is_written && image_bindings[i].first){
        auto& im=texture_cache.GetImage(image_bindings[i].first);
        char name[96];std::snprintf(name,sizeof(name),"d%02u-image%zu-%llx",n,i,(unsigned long long)im.info.guest_address);
        bink_dump_image(instance,scheduler,im,name);
      }
    }
    ResetBindings();'''
source=source.replace(needle,replacement)

needle='    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);'
assert source.count(needle)==2
prefill=r'''
    static unsigned preOrdinal=0;unsigned pn=preOrdinal++;
    if(pn==9 || pn==10){
      const auto& stage=pipeline->GetStage(Shader::LogicalStage::Compute);
      for(size_t j=0;j<stage.images.size() && j<image_bindings.size();j++){
        if(stage.images[j].is_written && image_bindings[j].first){
          auto& im=texture_cache.GetImage(image_bindings[j].first);
          if(im.info.guest_address!=0x59906000ULL && im.info.guest_address!=0x59d81800ULL)continue;
          im.Transit(vk::ImageLayout::eTransferDstOptimal,vk::AccessFlagBits2::eTransferWrite,{},cmdbuf);
          const vk::ImageSubresourceRange range{vk::ImageAspectFlagBits::eColor,0,1,0,1};
          cmdbuf.clearColorImage(im.GetImage(),vk::ImageLayout::eTransferDstOptimal,vk::ClearColorValue{.uint32=std::array<uint32_t,4>{17,17,17,17}},range);
          im.Transit(vk::ImageLayout::eGeneral,vk::AccessFlagBits2::eShaderRead|vk::AccessFlagBits2::eShaderWrite,{},cmdbuf);
          std::fprintf(stderr,"T72_SENTINEL n=%u guest=%llx value=17\n",pn,(unsigned long long)im.info.guest_address);
        }
      }
    }
'''+needle
source=source.replace(needle,prefill)
src=root/'sentinel-rasterizer.cpp';src.write_text(source);obj=root/'sentinel-rasterizer.o'
def run(cmd,label,cwd=None,env=None,timeout=240):
 p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout);(root/(label+'.log')).write_text(p.stdout+p.stderr);results.append(dict(label=label,command=cmd,cwd=str(cwd),environment={k:env[k] for k in ['LP_NUM_THREADS','XDG_DATA_HOME'] if env and k in env},exit=p.returncode));(root/'sentinel-commands.json').write_text(json.dumps(results,indent=2));print(label,p.returncode,flush=True);assert not p.returncode
cmd=compile.copy();cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj)
run(cmd,'compile-sentinel',cwd='/home/icasula/e3-t5-f952-20261123/build')
cmd=[str(obj) if x==str(base/'native/rasterizer.o') else x for x in link];binary=root/'sentinel-replay';cmd[cmd.index('-o')+1]=str(binary)
run(cmd,'link-sentinel',cwd='/home/icasula/e3-t5-f952-20261123/build')
for frame,target in [('001','0x55c20000'),('1686','0x56420000')]:
 rd=root/('sentinel-'+frame);rd.mkdir();(rd/'user-data').mkdir()
 env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 run(['/usr/bin/xvfb-run','-a','-e',str(rd/'xvfb.log'),str(binary),'/home/icasula/e3-t5-f952-20261123/generic-'+frame+'-v1/manifest.json',target],'sentinel-'+frame,cwd=rd,env=env)
