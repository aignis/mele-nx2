from pathlib import Path
import subprocess,json,re,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);s=Path('/home/icasula/e3-t89-bank/rasterizer.cpp').read_text()
# No change to graphics scheduling: observe handles without submitting/waiting.
def edit(m):
 text=m[0]
 text=text.replace('    if (!BindResources(pipeline)) {','    static unsigned t92counter=0;unsigned t92d=t92counter++;auto t92print=[&](const char*phase){std::fprintf(stderr,"T92_CMD d=%u hash=%llx phase=%s cmd=%llx tick=%llu\\n",t92d,(unsigned long long)pipeline->GetStage(Shader::LogicalStage::Compute).pgm_hash,phase,(unsigned long long)(uintptr_t)(VkCommandBuffer)scheduler.CommandBuffer(),(unsigned long long)scheduler.CurrentTick());};t92print("prepare-entry");\n    if (!BindResources(pipeline)) {',1)
 text=text.replace('    scheduler.EndRendering();','    t92print("prepare-return");\n    scheduler.EndRendering();',1)
 needle='    pipeline->BindResources(set_writes, buffer_barriers, push_data);'
 text=text.replace(needle,'    t92print("descriptor-bind-entry");\n'+needle+'\n    t92print("descriptor-bind-return");',1)
 text=text.replace('    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());','    t92print("dispatch-entry");\n    cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());',1)
 return text
s,n=re.subn(r'void Rasterizer::Dispatch(?:Direct|Indirect)\([^)]*\) \{.*?(?=\nu64 Rasterizer::Flush|\nvoid Rasterizer::Dispatch|\nvoid Rasterizer::|\nbool Rasterizer::)',edit,s,flags=re.S);assert n==4,n
(bank/'rasterizer.cpp').write_text(s)
commands=json.loads(Path('/home/icasula/e3-t89-bank/commands.json').read_text());c=commands[0].copy();c[c.index('-c')+1]=str(bank/'rasterizer.cpp');c[c.index('-o')+1]=str(bank/'rasterizer.o');link=[str(bank/'rasterizer.o') if x=='/home/icasula/e3-t89-bank/rasterizer.o' else x for x in commands[1]];link[link.index('-o')+1]=str(bank/'replay')
for label,cmd in [('compile',c),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f)
 assert r.returncode==0,label
(bank/'commands.json').write_text(json.dumps([c,link],indent=2))
