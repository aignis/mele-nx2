"""Allocation-only coherent f952 slice; no modern shadPS4 objects or cache instance."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--gcn-dir',type=Path);p.add_argument('--bda',action='store_true');p.add_argument('--source',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
s=a.source.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);r=Path(__file__).resolve().parents[1]
original=s/'src/video_core/buffer_cache/buffer.cpp';text=original.read_text();start=text.index('namespace VideoCore {');end=text.index('Buffer::Buffer(')
prefix='#include "video_core/buffer_cache/buffer.h"\n#include "common/assert.h"\n#include <stdexcept>\n#include <vk_mem_alloc.h>\n#undef ASSERT_MSG\n#define ASSERT_MSG(condition, ...) do {if (!(condition)) throw std::runtime_error("f952 allocator failure: " #condition);} while(0)\n'
(o/'normal_allocator.cpp').write_bytes((prefix+text[start:end]+'\n} // namespace VideoCore\n').encode())
flags='/I"'+str(r/'renderer/offscreen')+'" '+(a.preflight/'buffer.rsp').read_text();flags=flags[:flags.index(' /c ')].replace(' /Zs','').replace(' /showIncludes','')+' /Gy /Gw'
objects=[];commands=[]
main=r/('renderer/offscreen/f952_gcn_gpu.cpp' if a.gcn_dir else ('renderer/offscreen/nonsparse_bda_probe.cpp' if a.bda else 'renderer/offscreen/nonsparse_creation_probe.cpp'))
exe=o/('gcn-gpu.exe' if a.gcn_dir else 'normal-creation.exe')
extra=[]
if a.bda:
 import struct
 compiler='C:/VulkanSDK/1.4.363.0/Bin/glslc.exe'
 domain_header=(a.preflight/'include/video_core/buffer_cache/buffer_cache.h').read_text()
 domain=int(re.search(r'CACHING_NUMPAGES = u64\{1\} << \((\d+) -',domain_header)[1]);page=int(re.search(r'CACHING_PAGEBITS = (\d+)',domain_header)[1])
 cmd=[compiler,'--target-env=vulkan1.2','-O','-DME1_DOMAIN_BITS='+str(domain),'-DME1_PAGE_BITS='+str(page),str(r/'renderer/offscreen/nonsparse_bda.comp'),'-o',str(o/'bda.spv')]
 subprocess.run(cmd,check=True);commands.append(cmd);raw=(o/'bda.spv').read_bytes();words=struct.unpack('<'+'I'*(len(raw)//4),raw)
 (o/'bda_probe_spv.h').write_bytes(('#pragma once\n#include <cstdint>\ninline constexpr uint32_t kBdaProbeSpv[]={'+','.join(hex(x) for x in words)+'};\n').encode())
 (o/'glslc-version.txt').write_text(subprocess.check_output([compiler,'--version'],text=True))
 flags='/I"'+str(o)+'" '+flags;extra=[r/'renderer/offscreen/nonsparse_bda.comp',o/'bda.spv',o/'bda_probe_spv.h',o/'glslc-version.txt']
for src in [o/'normal_allocator.cpp',s/'src/video_core/renderer_vulkan/vk_common.cpp',main]:
 obj=o/(src.stem+'.obj');rsp=o/(src.stem+'.rsp');rsp.write_bytes((flags+' /c "'+str(src)+'" /Fo"'+str(obj)+'"').encode());cmd=['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(rsp)]
 p=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/(src.stem+'-build.txt')).write_text(p.stdout+p.stderr);commands.append(cmd)
 if p.returncode:raise RuntimeError(p.stdout+p.stderr)
 objects.append(obj)
cmd=['C:/Program Files/LLVM/bin/clang++.exe',*[str(x) for x in objects],'-o',str(exe),'-Wl,/OPT:REF,/OPT:ICF'];p=subprocess.run(cmd,cwd=o,capture_output=True,text=True);(o/'link.txt').write_text(p.stdout+p.stderr);commands.append(cmd)
if p.returncode:raise RuntimeError(p.stdout+p.stderr)
run_command=[str(exe)]+([str((a.gcn_dir/'gcn-original.spv').resolve()),str((a.gcn_dir/'gcn-resources.bin').resolve())] if a.gcn_dir else [])
p=subprocess.run(run_command,cwd=o,capture_output=True,text=True,timeout=60);(o/'run.txt').write_text(p.stdout+p.stderr)
files=[Path(__file__),main,*([r/"renderer/offscreen/probe_validation.h"] if a.bda or a.gcn_dir else []),*extra,r/'renderer/offscreen/guest_memory.h',a.preflight/'include/video_core/buffer_cache/buffer_cache.h',Path('C:/src/shadPS4/externals/vma/include/vk_mem_alloc.h'),Path('C:/src/shadPS4/externals/vulkan-headers/include/vulkan/vulkan.hpp'),original,s/'src/video_core/buffer_cache/buffer.h',s/'src/video_core/renderer_vulkan/vk_common.h',s/'src/video_core/renderer_vulkan/vk_common.cpp',o/'normal_allocator.cpp',*objects,exe,*([a.gcn_dir/'gcn-original.spv',a.gcn_dir/'gcn-resources.bin'] if a.gcn_dir else []),*[x for x in o.glob('*.rsp')]]
manifest=dict(scope=('original GCN translated by f952 on normal buffers; inline SSBO only, no full cache' if a.gcn_dir else 'synthetic BDA shader on f952 allocator; no guest GCN or full cache' if a.bda else 'f952 UniqueBuffer allocator and Vulkan transfer/BDA query only; no BufferCache, guest dispatch, or Switch'),commands=commands,run_command=run_command,exit=p.returncode,output=p.stdout+ p.stderr,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files])
(o/'results.json').write_text(json.dumps(manifest,indent=2));print(p.stdout,p.stderr);p.check_returncode()
