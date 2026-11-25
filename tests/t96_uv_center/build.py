from pathlib import Path
import json,subprocess,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t5-f952-20261123')
commands=json.loads(Path('/home/icasula/e3-t77-bank-20261125a/commands.json').read_text());source=Path(commands[0]['command'][commands[0]['command'].index('-c')+1]).read_text()
needle='    pipeline->BindResources(set_writes, buffer_barriers, push_data);'
assert source.count(needle)==8
# Only compute routes have din in scope; insert at the existing input-capture block endpoint.
needle='    pipeline->BindResources(set_writes, buffer_barriers, push_data);\n\n    const auto cmdbuf = scheduler.CommandBuffer();\n    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());'
assert source.count(needle)==4
source=source.replace(needle,'    const float t96_marker=(din==13 && std::getenv("T96_PROBE"))?12345.25f:0.0f;\n    std::memcpy(&push_data,&t96_marker,sizeof(t96_marker));\n'+needle)
(bank/'rasterizer.cpp').write_text(source)
c=commands[0]['command'].copy();c[c.index('-c')+1]=str(bank/'rasterizer.cpp');c[c.index('-o')+1]=str(bank/'rasterizer.o')
link=commands[1]['command'].copy();link=[str(bank/'rasterizer.o') if x.endswith('stages-rasterizer.o') else str(Path('/home/icasula/e3-t87-bank/shader_util.o')) if x.endswith('renderer_vulkan/vk_shader_util.cpp.o') else x for x in link];link[link.index('-o')+1]=str(bank/'replay')
assert str(bank/'rasterizer.o') in link
for label,cmd in [('compile',c),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd=base/'build',stdout=f,stderr=f)
 assert r.returncode==0,label
(bank/'commands.json').write_text(json.dumps([c,link],indent=2))
