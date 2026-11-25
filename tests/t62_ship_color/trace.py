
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
for variant in ['trace','legacy-mask']:
 text=trace
 if variant=='legacy-mask':
  text=text.replace('SelectForceGeneralAccessMask(image.binding.is_target)','vk::AccessFlagBits2::eShaderRead | vk::AccessFlagBits2::eColorAttachmentWrite | vk::AccessFlagBits2::eColorAttachmentRead')
 src=root/(variant+'-rasterizer.cpp');src.write_text(text);obj=root/(variant+'-rasterizer.o')
 cmd=compile.copy();cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj)
 def run(cmd,label,cwd=None,env=None,timeout=240):
  v=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout);(root/(label+'.log')).write_text(v.stdout+v.stderr);results.append(dict(label=label,command=cmd,cwd=str(cwd),exit=v.returncode));(root/'trace-commands.json').write_text(json.dumps(results,indent=2));print(label,v.returncode,flush=True);assert not v.returncode
 run(cmd,'compile-'+variant,cwd='/home/icasula/e3-t5-f952-20261123/build')
 cmd=[str(obj) if c==str(root/'native/rasterizer.o') else c for c in link];binary=root/('replay-'+variant);cmd[cmd.index('-o')+1]=str(binary)
 run(cmd,'link-'+variant,cwd='/home/icasula/e3-t5-f952-20261123/build')
 for frame,target in [('001','0x55c20000'),('1686','0x56420000')]:
  d=root/(variant+'-'+frame);d.mkdir();(d/'user-data').mkdir()
  env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(d/'user-data'))
  run(['/usr/bin/xvfb-run','-a','-e',str(d/'xvfb.log'),str(binary),'/home/icasula/e3-t5-f952-20261123/generic-'+frame+'-v1/manifest.json',target],variant+'-'+frame,cwd=d,env=env)
