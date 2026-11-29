"""Compile only a decoder using verbatim destination83 serializers; no renderer execution."""
from pathlib import Path
import json,subprocess,shutil,sys,hashlib
r=Path(__file__).resolve().parents[2]
tree=Path(sys.argv[1]);o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
source=tree/'video_core/renderer_vulkan/vk_pipeline_serialization.cpp';text=source.read_text()
def method(signature):
 start=text.index(signature);i=text.index('{',start);depth=1;j=i+1
 while depth:
  if text[j]=='{':depth+=1
  elif text[j]=='}':depth-=1
  j+=1
 return text[start:j]
methods=[]
for cls in ['ComputePipelineKey','ComputePipeline::SerializationSupport','GraphicsPipelineKey','GraphicsPipeline::SerializationSupport']:
 for verb,ret in [('Serialize','void'),('Deserialize','bool')]:methods.append(method(ret+' '+cls+'::'+verb+'('))
start=text.index('namespace Shader {');end=text.index('} // namespace Shader',start)+len('} // namespace Shader');shader=text[start:end]
# Retain the existing serializer object only after checking its source methods verbatim.
text_target=text
text=(r/'out/t73/pc-current/include/video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text()
for cls in ['ComputePipelineKey','ComputePipeline::SerializationSupport','GraphicsPipelineKey','GraphicsPipeline::SerializationSupport']:
 for verb,ret in [('Serialize','void'),('Deserialize','bool')]:
  assert method(ret+' '+cls+'::'+verb+'(') in methods
start=text.index('namespace Shader {');end=text.index('} // namespace Shader',start)+len('} // namespace Shader')
assert text[start:end]==shader, 'destination serializer differs from existing PC compiler'
(o/'native_serializers.inc').write_text('// Definitions supplied by verified existing native478 serializer object.'+chr(10))
base=r/'out/t73/pc-current';jobs=json.loads((base/'commands.json').read_text());_,cmd,cwd=next(j for j in jobs if j[0]=='shader_recompiler/recompiler.cpp');cmd=list(cmd)
cmd[1:1]=['-I'+str(tree),'-I'+str(o),'-ffunction-sections','-fdata-sections']
cmd[cmd.index('-c')+1]=str(r/'tests/t985/decode.cpp');cmd[cmd.index('-o')+1]=str(o/'decode.o');cmd[cmd.index('-MF')+1]=str(o/'decode.d')
with (o/'compile.log').open('w') as f:subprocess.run(cmd,cwd=cwd,check=True,stdout=f,stderr=subprocess.STDOUT)
link=json.loads((base/'link.json').read_text())
link=[str(o/'decode.o') if x==str(base/'main.o') else x for x in link]
link[link.index('-o')+1]=str(o/'decode')
with (o/'link.log').open('w') as f:subprocess.run(link,cwd=cwd,check=True,stdout=f,stderr=subprocess.STDOUT)
(o/'build.json').write_text(json.dumps(dict(source=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),compile=cmd,link=link),indent=2))
print(o/'decode')
