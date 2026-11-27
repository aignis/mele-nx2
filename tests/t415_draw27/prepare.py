from pathlib import Path
import subprocess,json
root=Path(__file__).resolve().parents[2];t=Path(__file__).parent;b=root/'bank';out=b/'t415'
out.mkdir(exist_ok=True)
s=(b/'rasterizer.cpp').read_text();(out/'rasterizer.cpp').write_text('#include <fstream>\n'+s.split('\n#else\n',1)[1].rsplit('\n#endif',1)[0])
p=Path('/home/icasula/e3-t5-f952-20261123/upstream/src/video_core/renderer_vulkan/vk_graphics_pipeline.cpp');(out/'graphics.cpp').write_bytes(p.read_bytes())
for n in ['rasterizer','graphics']:subprocess.run(['patch','--batch',str(out/(n+'.cpp')),str(t/(n+'.patch'))],check=True)
c=json.loads((b/'probe-commands.json').read_text());cmds=[]
for n in ['rasterizer','graphics']:
 cc=c[0].copy();cc[cc.index('-c')+1]=str(out/(n+'.cpp'));cc[cc.index('-o')+1]=str(out/(n+'.o'));cmds.append(cc)
link=[str(out/'rasterizer.o') if x==str(b/'rasterizer.o') else str(out/'graphics.o') if x.endswith('/vk_graphics_pipeline.cpp.o') else x for x in c[-1]];link[link.index('-o')+1]=str(out/'replay');cmds.append(link)
for i,cmd in enumerate(cmds):
 with (out/('build%d.log'%i)).open('w') as f:subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',stdout=f,stderr=f,check=True)
for n in ['run.py','run-depth.py','analyze.py']:(out/n).write_bytes((t/n).read_bytes())
