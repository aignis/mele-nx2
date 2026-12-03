"""Compile actual V1/new BindBuffers bodies with deterministic resource-effect witnesses."""
from pathlib import Path
import subprocess,sys,re
W=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True)
path='renderer/base133/layers/01/vk_rasterizer.cpp'
old=subprocess.check_output(['git','-C','/mnt/v/masseffect/me1-sw2' if sys.platform=='linux' else str(W),'show','50623881:'+path],text=True)
new=(W/path).read_text()
# Both caller variants keep texture-first preparation and invocation-owned indices.
def resource_body(s):
 a=s.index('bool Rasterizer::BindResources(');b=s.index('bool Rasterizer::IsComputeMetaClear(',a);return s[a:b]
assert resource_body(new).replace('pipeline->GetBufferOperations(*stage), ','')==resource_body(old)
assert new.count('BindBuffers(*stage, pipeline->GetBufferOperations(*stage), buffer_binding, push_data);')==2

def body(s,name):
 a=s.index('void Rasterizer::BindBuffers(');b=s.index('void Rasterizer::BindTextures(',a)
 return s[a:b].replace('Rasterizer::BindBuffers','Test::'+name)
# The production enum and plan are used; heavyweight guest resource structures are witnessed below.
resource=(W/'renderer/base133/base/shader_recompiler/resource.h').read_text();enum=re.search(r'enum class BufferType.*?};',resource,re.S).group()
(O/'shader_recompiler').mkdir(exist_ok=True);(O/'shader_recompiler/resource.h').write_text('#pragma once\nnamespace Shader { '+enum+' }')
source=(Path(__file__).with_name('witness.cpp')).read_text().replace('// BODIES',body(old,'V1')+body(new,'Plan'))
(O/'test.cpp').write_text(source)
subprocess.run(['g++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(O),'-I'+str(W/'renderer/base133/base'),str(O/'test.cpp'),'-o',str(O/'test')],check=True)
subprocess.run([str(O/'test')],check=True)
