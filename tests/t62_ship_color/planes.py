
from pathlib import Path
import subprocess,json,sys,os,hashlib
root=Path(sys.argv[1]);commands=json.loads((root/'commands.json').read_text());results=[]
compile=next(x['command'] for x in commands if '-c' in x['command'] and any('vk_rasterizer.cpp' in c for c in x['command']))
link=next(x['command'] for x in commands if '-o' in x['command'] and str(root/'native/replay-09') in x['command'])
source=(root/'src/video_core/renderer_vulkan/vk_rasterizer.cpp').read_text()
needle='            auto& image_view = texture_cache.FindTexture(image_id, desc);'
assert source.count(needle)==2
trace=source.replace(needle,needle+r'''
            std::fprintf(stderr,"T62_BIND guest=%llx width=%u height=%u format=%u storage=%u force=%u target=%u\n",
                (unsigned long long)image.info.guest_address,image.info.size.width,image.info.size.height,
                unsigned(image.info.pixel_format),unsigned(is_storage),unsigned(image.binding.force_general),unsigned(image.binding.is_target));
''')
trace='#include <fstream>'+chr(10)+trace
helper='static void bink_dump_image(const Vulkan::Instance& instance, Vulkan::Scheduler& scheduler,\n                            VideoCore::Image& img, const char* tag) {\n    const u32 w = img.info.size.width;\n    const u32 h = img.info.size.height;\n    const u32 bpp = std::max(1u, img.info.num_bits / 8u);\n    const u64 sz = u64(w) * h * bpp;\n    if (!sz || sz > 32 * 1024 * 1024) return;\n    VideoCore::Buffer dl(instance, scheduler, VideoCore::MemoryUsage::Download, 0,\n                         vk::BufferUsageFlagBits::eTransferDst, sz);\n    scheduler.EndRendering();\n    auto cmd = scheduler.CommandBuffer();\n    img.Transit(vk::ImageLayout::eTransferSrcOptimal, vk::AccessFlagBits2::eTransferRead, {}, cmd);\n    vk::BufferImageCopy region{\n        .bufferOffset = 0,\n        .bufferRowLength = w,\n        .bufferImageHeight = h,\n        .imageSubresource = {vk::ImageAspectFlagBits::eColor, 0, 0, 1},\n        .imageOffset = {0, 0, 0},\n        .imageExtent = {w, h, 1},\n    };\n    cmd.copyImageToBuffer(img.GetImage(), vk::ImageLayout::eTransferSrcOptimal, dl.Handle(), region);\n    const vk::BufferMemoryBarrier2 post{\n        .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,\n        .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,\n        .dstStageMask = vk::PipelineStageFlagBits2::eHost,\n        .dstAccessMask = vk::AccessFlagBits2::eHostRead,\n        .buffer = dl.Handle(),\n        .offset = 0,\n        .size = sz,\n    };\n    cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &post});\n    scheduler.Flush();\n    scheduler.Finish();\n    const u8* ptr = dl.mapped_data.data();\n    u64 nz = 0, eq0 = 0;\n    u32 mn = 255, mx = 0;\n    for (u64 i = 0; i < sz; ++i) {\n        u8 v = ptr[i];\n        if (v) ++nz; else ++eq0;\n        if (v < mn) mn = v;\n        if (v > mx) mx = v;\n    }\n    std::fprintf(stderr, "BINK_DUMP %s addr=0x%llx %ux%u bpp=%u fmt=%u tile=%u nz=%llu/%llu (zero=%.1f%%) min=%u max=%u\\n",\n                 tag, (unsigned long long)img.info.guest_address, w, h, bpp,\n                 unsigned(img.info.pixel_format), unsigned(img.info.tile_mode),\n                 (unsigned long long)nz, (unsigned long long)sz, 100.0 * double(eq0) / double(sz), mn, mx);\n    std::string path = std::string("./") + tag + ".bin";\n    std::ofstream f(path, std::ios::binary);\n    f.write(reinterpret_cast<const char*>(ptr), sz);\n}'
trace=trace.replace('namespace Vulkan {','namespace { '+helper+' }'+chr(10)+'namespace Vulkan {')
needle='    DebugState.IncDrawCall();'+chr(10)+chr(10)+'    ResetBindings();'
dump='''    DebugState.IncDrawCall();
    for(auto id:bound_images){auto& im=texture_cache.GetImage(id);
      if(im.info.guest_address==0x59906000ULL)bink_dump_image(instance,scheduler,im,"t62-y");
      if(im.info.guest_address==0x59d81800ULL)bink_dump_image(instance,scheduler,im,"t62-uv");
    }
    ResetBindings();'''
assert trace.count(needle)>=2
trace=trace.replace(needle,dump)
for variant in ['planes','planes-legacy-mask']:
 text=trace
 if variant=='planes-legacy-mask':
  text=text.replace('SelectForceGeneralAccessMask(image.binding.is_target)','vk::AccessFlagBits2::eShaderRead | vk::AccessFlagBits2::eColorAttachmentWrite | vk::AccessFlagBits2::eColorAttachmentRead')
 src=root/(variant+'-rasterizer.cpp');src.write_text(text);obj=root/(variant+'-rasterizer.o')
 cmd=compile.copy();cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj)
 def run(cmd,label,cwd=None,env=None,timeout=240):
  v=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout);(root/(label+'.log')).write_text(v.stdout+v.stderr);results.append(dict(label=label,command=cmd,cwd=str(cwd),exit=v.returncode));(root/'plane-commands.json').write_text(json.dumps(results,indent=2));print(label,v.returncode,flush=True);assert not v.returncode
 run(cmd,'compile-'+variant,cwd='/home/icasula/e3-t5-f952-20261123/build')
 cmd=[str(obj) if c==str(root/'native/rasterizer.o') else c for c in link];binary=root/('replay-'+variant);cmd[cmd.index('-o')+1]=str(binary)
 run(cmd,'link-'+variant,cwd='/home/icasula/e3-t5-f952-20261123/build')
 for frame,target in [('001','0x55c20000')]:
  d=root/(variant+'-'+frame);d.mkdir();(d/'user-data').mkdir()
  env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(d/'user-data'))
  run(['/usr/bin/xvfb-run','-a','-e',str(d/'xvfb.log'),str(binary),'/home/icasula/e3-t5-f952-20261123/generic-'+frame+'-v1/manifest.json',target],variant+'-'+frame,cwd=d,env=env)
