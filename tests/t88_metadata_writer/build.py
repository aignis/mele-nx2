from pathlib import Path
import json,subprocess,sys,re
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a');
for nm,h in [('d9','53f1d333'),('d10','931fd64a'),('d11','50707da1')]:
 f=next((base/'stages-001/user-data').rglob('0x00000000'+h+'_0.spv'));b=f.read_bytes();(bank/(nm+'.spv')).write_bytes(b[b.index(bytes.fromhex('03022307')):])
cmds=json.loads((base/'commands.json').read_text());s=(base/'stages-rasterizer.cpp').read_text()
s=s.replace('if(!size || size>64*1024*1024)throw std::runtime_error("input snapshot exceeds bank bound");','if(!size || size>64*1024*1024)continue;')
s=s.replace('cmd.copyBuffer(buf->Handle(),dl.Handle(),vk::BufferCopy{off,0,size});','cmd.copyBuffer(bi==0?buffer_infos[0].buffer:buf->Handle(),dl.Handle(),vk::BufferCopy{bi==0?buffer_infos[0].offset:off,0,size});')
s=s.replace('for(size_t bi=0;bi<istage.buffers.size();bi++){','for(size_t bi=0;bi<istage.buffers.size();bi++){if(din<=11 && bi>1)continue;')
s=s.replace('if(din==12 || din==13)','if(din>=9 && din<=13)')
a=s.index('    static unsigned inputOrdinal=0;');b=s.index('    pipeline->BindResources(set_writes, buffer_barriers, push_data);',a)
block=s[a:b];post=block.replace('static unsigned inputOrdinal=0;unsigned din=inputOrdinal++;','unsigned din=n;').replace('d%02u-push.bin','d%02u-postpush.bin').replace('d%02u-input%zu-','d%02u-postinput%zu-')
# Make every instrumented shader storage write visible to transfer reads,
# including the diagnostic tail which original resource metadata marks readonly.
post='\n    {auto cb=scheduler.CommandBuffer();const vk::MemoryBarrier2 mb{.srcStageMask=vk::PipelineStageFlagBits2::eComputeShader,.srcAccessMask=vk::AccessFlagBits2::eShaderWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferRead};cb.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&mb});}\n'+post
needle='    ResetBindings();';# only replace in the diagnostic ordinal block, not other reset sites
s,count=re.subn(r'(static unsigned ordinal=0;.*?)(    ResetBindings\(\);)',lambda m:m[1]+'{'+post+'}'+m[2],s,flags=re.S);assert count==4
(bank/'rasterizer.cpp').write_text(s)
c=cmds[0]['command'].copy();c[c.index('-c')+1]=str(bank/'rasterizer.cpp');c[c.index('-o')+1]=str(bank/'rasterizer.o')
# Reuse T87 module override recipe, replacing only its two hashes with the3 producer hashes.
g=Path('/home/icasula/e3-t87-bank/shader_util.cpp').read_text();lo=g.index(' const char* name=');hi=g.index(';',lo);conds=[]
for nm in ['d9','d10','d11']:
 h=14695981039346656037
 for v in (bank/(nm+'.spv')).read_bytes():h=((h^v)*1099511628211)&((1<<64)-1)
 conds.append('h=='+hex(h)+'ULL?"'+nm+'.spv":')
g=g[:lo]+' const char* name='+''.join(conds)+'nullptr'+g[hi:];(bank/'shader_util.cpp').write_text(g)
uc=c.copy();uc[uc.index('-c')+1]=str(bank/'shader_util.cpp');uc[uc.index('-o')+1]=str(bank/'shader_util.o')
link=cmds[1]['command'].copy();link=[str(bank/'shader_util.o') if x.endswith('renderer_vulkan/vk_shader_util.cpp.o') else str(bank/'rasterizer.o') if x==str(base/'stages-rasterizer.o') else x for x in link];link[link.index('-o')+1]=str(bank/'replay')
for label,cmd in [('compile',c),('compile-util',uc),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f)
 assert r.returncode==0,label
(bank/'build-commands.json').write_text(json.dumps([c,uc,link],indent=2))
