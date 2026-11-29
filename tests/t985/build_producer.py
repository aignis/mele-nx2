"""Link the offline compiler entry using verified native compiler objects and existing support."""
from pathlib import Path
import json,subprocess,sys,shutil
r=Path(__file__).resolve().parents[2];tree=Path(sys.argv[1]);native=Path(sys.argv[2]);o=Path(sys.argv[3]);o.mkdir(parents=True,exist_ok=False);entry=Path(sys.argv[4]) if len(sys.argv)>4 else r/'tests/t985/produce_compute.cpp'
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
source=(tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();start=source.index('namespace Shader {');end=source.index('} // namespace Shader',start)+len('} // namespace Shader')
(o/'shader_serializers.inc').write_text(source[start:end])
base=r/'out/t73/pc-current';jobs=json.loads((base/'commands.json').read_text());_,cmd,cwd=next(j for j in jobs if j[0]=='shader_recompiler/recompiler.cpp');cmd=list(cmd)
cmd[1:1]=['-ftrivial-auto-var-init=zero','-D__SWITCH__','-I'+str(tree),'-I'+str(o),'-include',str(tree/'t8_guest_memory.h'),'-ffunction-sections','-fdata-sections']
if (tree/'compiler_destination.h').exists():cmd[1:1]=['-DT985_DESTINATION89']
cmd[cmd.index('-c')+1]=str(entry);cmd[cmd.index('-o')+1]=str(o/'producer.o');cmd[cmd.index('-MF')+1]=str(o/'producer.d')
with (o/'compile.log').open('w') as f:subprocess.run(cmd,cwd=cwd,check=True,stdout=f,stderr=subprocess.STDOUT)
# General support only: fail-closed assertions, OS logging/path support and format tables.
extra=[]
for label,src in [('support',r/'tests/t985/compiler_support.cpp'),('path',tree/'common/path_util.cpp')]:
 c=list(cmd);c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(o/(label+'.o'));c[c.index('-MF')+1]=str(o/(label+'.d'))
 with (o/(label+'.log')).open('w') as f:subprocess.run(c,cwd=cwd,check=True,stdout=f,stderr=subprocess.STDOUT)
 extra.append(str(o/(label+'.o')))
original=json.loads((base/'link.json').read_text());link=[]
for x in original:
 if x.endswith('.o'):
  if 'shader_recompiler__' in x:link.append(str(native/Path(x).name))
  elif '/src/common/assert.cpp.o' in x or '/src/common/path_util.cpp.o' in x:pass
  elif '/src/common/' in x or '/src/core/emulator_settings.cpp.o' in x or x.endswith('video_core__amdgpu__pixel_format.cpp.o'):link.append(x)
  elif x==str(base/'main.o'):link.append(str(o/'producer.o'))
 else:link.append(x)
link[link.index('-o')+1]=str(o/'producer');link[1:1]=extra
with (o/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,check=True,stdout=f,stderr=subprocess.STDOUT)
(o/'build.json').write_text(json.dumps(dict(compile=cmd,link=link,scope='offline shader compiler entry; renderer is not initialized'),indent=2))
print(o/'producer')
