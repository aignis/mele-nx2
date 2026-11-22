"""Isolated Core::Memory/Liverpool bridge; original sources/objects remain read-only."""
import argparse,difflib,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--sequence',action='store_true');p.add_argument('--upstream',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--historical',type=Path,required=True);a=p.parse_args()
u=a.upstream.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);h=a.historical.resolve();r=Path(__file__).resolve().parents[1]
def save(path,s):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(s.encode())
header=(u/'src/core/memory.h').read_text();marker='namespace Core {';assert header.count(marker)==1
api="""
// Experimental explicit boundary. Install before workers start; detach only after join.
struct GuestMemoryAccess {
    void* context{};
    bool (*read)(void*, u64, void*, u64){};
    bool (*write)(void*, u64, const void*, u64){};
};
void SetGuestMemoryAccess(GuestMemoryAccess access);
bool HasGuestMemoryAccess();
"""
save(o/'include/core/memory.h',header.replace(marker,marker+api))
src=(u/'src/core/memory.cpp').read_text();src=src.replace('#include <boost/container/small_vector.hpp>','#include <boost/container/small_vector.hpp>\n#include <stdexcept>')
impl="""
namespace {
GuestMemoryAccess external_access;
}
void SetGuestMemoryAccess(GuestMemoryAccess access) {
    if ((access.read == nullptr) != (access.write == nullptr))
        throw std::runtime_error("incomplete guest memory access callbacks");
    external_access = access;
}
bool HasGuestMemoryAccess() { return external_access.read != nullptr; }
"""
src=src.replace(marker,marker+impl)
sig='void MemoryManager::CopySparseMemory(VAddr virtual_addr, u8* dest, u64 size) {';assert src.count(sig)==1
src=src.replace(sig,sig+"""
    if (external_access.read) {
        if (!external_access.read(external_access.context, virtual_addr, dest, size))
            throw std::runtime_error("external guest read rejected");
        return;
    }
""")
sig='bool MemoryManager::TryWriteBacking(void* address, const void* data, u64 size) {';assert src.count(sig)==1
src=src.replace(sig,sig+"""
    if (external_access.write)
        return external_access.write(external_access.context, reinterpret_cast<VAddr>(address), data, size);
""")
save(o/'memory_bridge.cpp',src)
src=(u/'src/video_core/amdgpu/liverpool.cpp').read_text();src=src.replace('#include <boost/preprocessor/stringize.hpp>','#include <boost/preprocessor/stringize.hpp>\n#include <stdexcept>')
old='std::memcpy(address, write_data->data, data_size);';assert src.count(old)==1
src=src.replace(old,"""if (Core::HasGuestMemoryAccess()) {
                        if (!Core::Memory::Instance()->TryWriteBacking(address, write_data->data, data_size))
                            throw std::runtime_error("WRITE_DATA guest range rejected");
                    } else {
                        std::memcpy(address, write_data->data, data_size);
                    }""")
if a.sequence:
 from upstream_command_overlay import apply
 src=apply(u,o,src)
save(o/'liverpool_bridge.cpp',src)
# Reuse historical compiler and link settings, replace only the three translation units.
cc='C:/Program Files/LLVM/bin/clang-cl.exe';ld='C:/Program Files/LLVM/bin/lld-link.exe'
flags=(h/'upstream_submit.rsp').read_text();flags=flags[:flags.index(' /c ')];flags='/I"'+str(o/'include')+'" '+flags
objects=[h/"vk_instance_offscreen.obj",h/"tile_manager_offscreen.obj",h/"vk_rasterizer_offscreen.obj"]; commands=[]
main=r/('renderer/offscreen/upstream_command_sequence.cpp' if a.sequence else 'renderer/offscreen/upstream_memory_probe.cpp')
for path in [o/'memory_bridge.cpp',o/'liverpool_bridge.cpp',main]:
 obj=o/(path.stem+'.obj');cmd=[cc,'@'+str(o/(path.stem+'.rsp'))];save(o/(path.stem+'.rsp'),flags+' /c "'+str(path)+'" /Fo"'+str(obj)+'" /I"'+str(r/'renderer/offscreen')+'"')
 proc=subprocess.run(cmd,cwd=u/'build',capture_output=True,text=True);save(o/(path.stem+'-build.txt'),proc.stdout+proc.stderr)
 commands.append(cmd)
 if proc.returncode:raise RuntimeError(proc.stdout+proc.stderr)
 objects.append(obj)
# Direct objects override original archive members. Both classes keep their binary layout.
link=(h/'link.rsp').read_text();start=link.index(' externals');libs=link[start:]
rsp='/OUT:"'+str(o/'memory-probe.exe')+'" /SUBSYSTEM:CONSOLE /OPT:REF /OPT:ICF /MAP:"'+str(o/'memory-probe.map')+'" '+' '.join('"'+str(x)+'"' for x in objects)+' "'+str(h/'upstream.lib')+'"'+libs
save(o/'link.rsp',rsp);proc=subprocess.run([ld,'@'+str(o/'link.rsp')],cwd=u/'build',capture_output=True,text=True);save(o/'link.txt',proc.stdout+proc.stderr)
if proc.returncode:raise RuntimeError(proc.stdout+proc.stderr)
runs=[]
for mode in (['normal','chain','invalid-ib','invalid-wait','invalid-write'] if a.sequence else ['write']):
 command=[str(o/'memory-probe.exe')]+([mode] if a.sequence else [])
 proc=subprocess.run(command,cwd=o,capture_output=True,text=True,timeout=30);save(o/(mode+'-run.txt'),proc.stdout+proc.stderr)
 expected=41 if mode.startswith('invalid-') else 0
 passed=proc.returncode==expected and (('ACCESS_REJECTED' in proc.stdout) if expected else ('PASS' in proc.stdout))
 runs.append(dict(mode=mode,command=command,exit=proc.returncode,expected_exit=expected,passed=passed,output=proc.stdout+proc.stderr))
save(o/'run.txt',''.join(x['output'] for x in runs))
patches=[]
extra=[(u/'src/video_core/amdgpu/pm4_cmds.h',o/'include/video_core/amdgpu/pm4_cmds.h')] if a.sequence else []
for source,generated in [(u/'src/core/memory.h',o/'include/core/memory.h'),(u/'src/core/memory.cpp',o/'memory_bridge.cpp'),(u/'src/video_core/amdgpu/liverpool.cpp',o/'liverpool_bridge.cpp'),*extra]:
 patches.extend(difflib.unified_diff(source.read_text().splitlines(True),generated.read_text().splitlines(True),fromfile='a/'+str(source.relative_to(u)).replace(chr(92),'/'),tofile='b/'+str(source.relative_to(u)).replace(chr(92),'/')))
save(o/'upstream-bridge.patch',''.join(patches))
files=[Path(__file__),r/'renderer/offscreen/guest_memory.h',h/'provenance.json',o/'upstream-bridge.patch',u/'src/core/memory.h' ,u/'src/core/memory.cpp',u/'src/video_core/amdgpu/liverpool.cpp',o/'include/core/memory.h',o/'memory_bridge.cpp',o/'liverpool_bridge.cpp',main,*([r/'scripts/upstream_command_overlay.py',u/'src/video_core/amdgpu/pm4_cmds.h',o/'include/video_core/amdgpu/pm4_cmds.h'] if a.sequence else []),h/'upstream.lib',h/'vk_instance_offscreen.obj',h/'tile_manager_offscreen.obj',h/'vk_rasterizer_offscreen.obj',o/'memory-probe.exe']
manifest=dict(upstream_commit=subprocess.check_output(['git','-C',str(u),'rev-parse','HEAD'],text=True).strip(),upstream_dirty=subprocess.check_output(['git','-C',str(u),'status','--short'],text=True),commands=commands,runs=runs,passed=all(x['passed'] for x in runs),files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files])
save(o/'results.json',json.dumps(manifest,indent=2));print(json.dumps(runs,indent=2))
if not manifest['passed']:raise RuntimeError('command probe failed')
