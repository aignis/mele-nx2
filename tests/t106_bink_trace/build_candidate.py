from pathlib import Path
import subprocess,json,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);base=Path('/home/icasula/e3-t77-bank-20261125a');s=(base/'stages-rasterizer.cpp').read_text();needle='        BindBuffers(*stage, binding, push_data);\n        BindTextures(*stage, binding);'
replacement='        // Texture preparation may merge or replace cached buffers used for uploads.\n        // Resolve those dependencies before capturing the final buffer descriptors.\n        auto texture_binding = binding;\n        texture_binding.unified += stage->buffers.size();\n        BindTextures(*stage, texture_binding);\n        BindBuffers(*stage, binding, push_data);\n        binding.unified = texture_binding.unified;'
assert s.count(needle)==2;s=s.replace(needle,replacement);(bank/'rasterizer.cpp').write_text(s)
cmds=json.loads((base/'commands.json').read_text());cc=cmds[0]['command'].copy();cc[cc.index('-c')+1]=str(bank/'rasterizer.cpp');cc[cc.index('-o')+1]=str(bank/'rasterizer.o');link=cmds[1]['command'].copy();link=[str(bank/'rasterizer.o') if x==str(base/'stages-rasterizer.o') else x for x in link];link[link.index('-o')+1]=str(bank/'replay')
for label,c in [('compile',cc),('link',link)]:
 with (bank/(label+'.log')).open('w') as f:subprocess.run(c,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
(bank/'commands.json').write_text(json.dumps([cc,link],indent=2))
