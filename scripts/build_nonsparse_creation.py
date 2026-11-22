"""Allocation-only coherent f952 slice; no modern shadPS4 objects or cache instance."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
s=a.source.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);r=Path(__file__).resolve().parents[1]
original=s/'src/video_core/buffer_cache/buffer.cpp';text=original.read_text();start=text.index('namespace VideoCore {');end=text.index('Buffer::Buffer(')
prefix='#include "video_core/buffer_cache/buffer.h"\n#include "common/assert.h"\n#include <stdexcept>\n#include <vk_mem_alloc.h>\n#undef ASSERT_MSG\n#define ASSERT_MSG(condition, ...) do {if (!(condition)) throw std::runtime_error("f952 allocator failure: " #condition);} while(0)\n'
(o/'normal_allocator.cpp').write_bytes((prefix+text[start:end]+'\n} // namespace VideoCore\n').encode())
flags='/I"'+str(r/'renderer/offscreen')+'" '+(a.preflight/'buffer.rsp').read_text();flags=flags[:flags.index(' /c ')].replace(' /Zs','').replace(' /showIncludes','')+' /Gy /Gw'
objects=[];commands=[]
for src in [o/'normal_allocator.cpp',s/'src/video_core/renderer_vulkan/vk_common.cpp',r/'renderer/offscreen/nonsparse_creation_probe.cpp']:
 obj=o/(src.stem+'.obj');rsp=o/(src.stem+'.rsp');rsp.write_bytes((flags+' /c "'+str(src)+'" /Fo"'+str(obj)+'"').encode());cmd=['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(rsp)]
 p=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/(src.stem+'-build.txt')).write_text(p.stdout+p.stderr);commands.append(cmd)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 objects.append(obj)
cmd=['C:/Program Files/LLVM/bin/clang++.exe',*[str(x) for x in objects],'-o',str(o/'normal-creation.exe'),'-Wl,/OPT:REF,/OPT:ICF'];p=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/'link.txt').write_text(p.stdout+p.stderr);commands.append(cmd)
if p.returncode:raise RuntimeError(p.stdout+p.stderr)
p=subprocess.run([str(o/'normal-creation.exe')],cwd=o,capture_output=True,text=True,timeout=60);(o/'run.txt').write_text(p.stdout+p.stderr)
files=[Path(__file__),r/'renderer/offscreen/nonsparse_creation_probe.cpp',r/'renderer/offscreen/guest_memory.h',a.preflight/'include/video_core/buffer_cache/buffer_cache.h',Path('C:/src/shadPS4/externals/vma/include/vk_mem_alloc.h'),Path('C:/src/shadPS4/externals/vulkan-headers/include/vulkan/vulkan.hpp'),original,s/'src/video_core/buffer_cache/buffer.h',s/'src/video_core/renderer_vulkan/vk_common.h',s/'src/video_core/renderer_vulkan/vk_common.cpp',o/'normal_allocator.cpp',*objects,o/'normal-creation.exe',*[x for x in o.glob('*.rsp')]]
manifest=dict(scope='f952 UniqueBuffer allocator and Vulkan transfer/BDA query only; no BufferCache, guest dispatch, or Switch',commands=commands,exit=p.returncode,output=p.stdout+ p.stderr,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files])
(o/'results.json').write_text(json.dumps(manifest,indent=2));print(p.stdout,p.stderr);p.check_returncode()
