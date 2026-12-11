from pathlib import Path
import json,subprocess,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a');cmds=json.loads((base/'commands.json').read_text());s=(base/'stages-rasterizer.cpp').read_text()
needle='    pipeline->BindResources(set_writes, buffer_barriers, push_data);\n\n    const auto cmdbuf = scheduler.CommandBuffer();\n    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());'
assert s.count(needle)==4
s=s.replace(needle,'    const float marker=(din==10 && std::getenv("T106_ON"))?12345.25f:0.0f;\n    std::memcpy(&push_data,&marker,4);\n'+needle)
needle='    scheduler.EndRendering();scheduler.Finish();'
assert s.count(needle)==4
post='\n    if(n==10){\n      const u64 size=1152;\n      VideoCore::Buffer dl(instance,scheduler,VideoCore::MemoryUsage::Download,0,vk::BufferUsageFlagBits::eTransferDst,size);\n      auto cmd=scheduler.CommandBuffer();\n      const vk::MemoryBarrier2 mb{.srcStageMask=vk::PipelineStageFlagBits2::eComputeShader,.srcAccessMask=vk::AccessFlagBits2::eShaderWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferRead};\n      cmd.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&mb});\n      cmd.copyBuffer(buffer_infos[0].buffer,dl.Handle(),vk::BufferCopy{buffer_infos[0].offset,0,size});\n      const vk::BufferMemoryBarrier2 host{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=dl.Handle(),.offset=0,.size=size};\n      cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&host});scheduler.Finish();\n      std::ofstream f("d10-record.bin",std::ios::binary);f.write(reinterpret_cast<const char*>(dl.mapped_data.data()),size);\n    }\n'
s=s.replace(needle,needle+post);(bank/'rasterizer.cpp').write_text(s)
f=next((base/'stages-001/user-data').rglob('0x00000000931fd64a_0.spv'));b=f.read_bytes();b=b[b.index(bytes.fromhex('03022307')):];(bank/'d10-original.spv').write_bytes(b);h=14695981039346656037
for v in b:h=((h^v)*1099511628211)&((1<<64)-1)
g=Path('/home/icasula/e3-t87-bank/shader_util.cpp').read_text();lo=g.index(' const char* name=');hi=g.index(';',lo);g=g[:lo]+' const char* name=h=='+hex(h)+'ULL?"d10.spv":nullptr'+g[hi:];(bank/'shader_util.cpp').write_text(g)
c=cmds[0]['command'].copy();c[c.index('-c')+1]=str(bank/'rasterizer.cpp');c[c.index('-o')+1]=str(bank/'rasterizer.o');uc=c.copy();uc[uc.index('-c')+1]=str(bank/'shader_util.cpp');uc[uc.index('-o')+1]=str(bank/'shader_util.o')
link=cmds[1]['command'].copy();link=[str(bank/'shader_util.o') if x.endswith('renderer_vulkan/vk_shader_util.cpp.o') else str(bank/'rasterizer.o') if x==str(base/'stages-rasterizer.o') else x for x in link];link[link.index('-o')+1]=str(bank/'replay')
for label,cmd in [('compile',c),('compile-util',uc),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f)
 assert r.returncode==0,label
(bank/'commands.json').write_text(json.dumps([c,uc,link],indent=2))
