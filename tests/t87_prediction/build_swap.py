from pathlib import Path
import subprocess,json,sys
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True)
base=Path('/home/icasula/e3-t5-f952-20261123');source=(base/'upstream/src/video_core/renderer_vulkan/vk_shader_util.cpp').read_text()
source='#include <fstream>\n#include <cstdlib>\n'+source
needle='vk::ShaderModule CompileSPV(std::span<const u32> code, vk::Device device) {'
extra='\n std::vector<u32> patched;uint64_t h=14695981039346656037ULL;\n for(auto v:std::as_bytes(code))h=(h^std::to_integer<unsigned char>(v))*1099511628211ULL;\n const char* name=h==0x4d601e12adfaa70bULL?"y.spv":h==0x6a14acae5e21f76dULL?"uv.spv":nullptr;\n if(name){std::string path=std::string(std::getenv("T87_PATCH"))+"/"+name;std::ifstream f(path,std::ios::binary|std::ios::ate);if(!f)std::abort();auto sz=f.tellg();patched.resize(size_t(sz)/4);f.seekg(0);f.read(reinterpret_cast<char*>(patched.data()),sz);code=patched;std::fprintf(stderr,"PATCHED %s 0\\n",name);}\n'
assert source.count(needle)==1;source=source.replace(needle,needle+extra);(bank/'shader_util.cpp').write_text(source)
commands=json.loads(Path('/home/icasula/e3-t77-bank-20261125a/commands.json').read_text())
c=commands[0]['command'].copy();c[c.index('-c')+1]=str(bank/'shader_util.cpp');c[c.index('-o')+1]=str(bank/'shader_util.o')
link=commands[1]['command'].copy();link=[str(bank/'shader_util.o') if x.endswith('renderer_vulkan/vk_shader_util.cpp.o') else x for x in link];link[link.index('-o')+1]=str(bank/'stages-swap')
for label,cmd in [('compile-swap',c),('link-swap',link)]:
 with (bank/(label+'.log')).open('w') as f:r=subprocess.run(cmd,cwd=base/'build',stdout=f,stderr=f)
 assert r.returncode==0,label
(bank/'build-commands.json').write_text(json.dumps([c,link],indent=2))
