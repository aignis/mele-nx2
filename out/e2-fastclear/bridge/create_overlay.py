from pathlib import Path
import json, hashlib
b=Path('V:/masseffect/me1-sw2/out/e2-fastclear'); r=Path('V:/masseffect/me1-sw2/out/wt-e3-vcore/out/e3-nonsparse-source/coherent');o=b/'overlay';o.mkdir(exist_ok=True); audit=[]
def sub(s,a,c,label,n=1):
 count=s.count(a)
 if count!=n:raise RuntimeError(f'{label}: expected {n}, got {count}')
 audit.append({'point':label,'matches':count});return s.replace(a,c)
def save(name,s):
 p=o/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(s.encode())
header=(r/'src/core/memory.h').read_text();api='''\nstruct GuestMemoryAccess { void* context{}; bool (*read)(void*,u64,void*,u64){}; bool (*write)(void*,u64,const void*,u64){}; };\nvoid SetGuestMemoryAccess(GuestMemoryAccess);\nbool HasGuestMemoryAccess();\n''';header=sub(header,'namespace Core {','namespace Core {'+api,'core header');save('include/core/memory.h',header)
s=(r/'src/core/memory.cpp').read_text(); impl='''\nnamespace { GuestMemoryAccess external_access; }\nvoid SetGuestMemoryAccess(GuestMemoryAccess a) { if ((a.read==nullptr)!=(a.write==nullptr)) throw std::runtime_error("incomplete callbacks"); external_access=a; }\nbool HasGuestMemoryAccess() { return external_access.read!=nullptr; }\n''';s=sub(s,'namespace Core {','namespace Core {'+impl,'core implementation');s=sub(s,'void MemoryManager::CopySparseMemory(VAddr virtual_addr, u8* dest, u64 size) {','void MemoryManager::CopySparseMemory(VAddr virtual_addr, u8* dest, u64 size) {\n if(external_access.read){if(!external_access.read(external_access.context,virtual_addr,dest,size)) throw std::runtime_error("guest read rejected");return;}','read callback');s=sub(s,'bool MemoryManager::TryWriteBacking(void* address, const void* data, u64 size) {','bool MemoryManager::TryWriteBacking(void* address, const void* data, u64 size) {\n if(external_access.write) return external_access.write(external_access.context,reinterpret_cast<VAddr>(address),data,size);','write callback');save('memory_bridge.cpp',s)
s=(b/'frozen/buffer-cache-adapted.cpp').read_text();old='''            u32* buffer = std::bit_cast<u32*>(address);
            std::fill(buffer, buffer + num_bytes / sizeof(u32), value);''';new='''            FastClearBridge::Scope scope(FastClearBridge::Operation::Fill);
            std::vector<u32> words(num_bytes / sizeof(u32), value);
            if (!memory->TryWriteBacking(std::bit_cast<void*>(address), words.data(), num_bytes)) throw std::runtime_error("fill rejected");
            ++FastClearBridge::cpu_fills;''';s=sub(s,old,new,'cpu fill');s='#include "fastclear_memory.h"\n'+s;save('buffer_cache.cpp',s)
s=(b/'frozen/texture-cache.cpp').read_text();
for marker in ['const u8* addr = std::bit_cast<u8*>(image.info.guest_address);','const auto addr = std::bit_cast<u8*>(image.info.guest_address);']:
 n=2 if marker.startswith('const u8') else 1;s=sub(s,marker,'throw std::runtime_error("direct texture guest hash forbidden");\n        '+marker,'texture hash '+str(n),n)
save('texture_cache.cpp',s)
(o/'audit.json').write_text(json.dumps(audit,indent=2))

import sys
sys.path.insert(0,str(r.parents[2]/"scripts"))
from upstream_command_overlay import apply
s=(r/"src/video_core/amdgpu/liverpool.cpp").read_text()
pm4=(r/"src/video_core/amdgpu/pm4_cmds.h").read_text()
old_wait="    bool Test(std::span<const u32> regs) const {\n        u32 value = mem_space.Value() == MemSpace::Memory ? *Address() : regs[Reg()];\n        switch (function.Value()) {"
new_wait="    bool Test(std::span<const u32> regs) const {\n        u32 value = mem_space.Value() == MemSpace::Memory ? *Address() : regs[Reg()];\n        return TestValue(value);\n    }\n    bool TestValue(u32 value) const {\n        switch (function.Value()) {"
save("include/video_core/amdgpu/pm4_cmds.h",sub(pm4,old_wait,new_wait,"PM4 TestValue"))
old_wait="""                const u64* wait_addr = wait_reg_mem->Address<u64*>();
                if (vo_port->IsVoLabel(wait_addr) &&"""
new_wait="""                const auto test_wait = [&] {
                    if (!Core::HasGuestMemoryAccess()) return wait_reg_mem->Test(regs.reg_array);
                    u32 value{};
                    if (wait_reg_mem->mem_space.Value() == PM4CmdWaitRegMem::MemSpace::Memory)
                        Core::Memory::Instance()->CopySparseMemory(wait_reg_mem->Address<VAddr>(), reinterpret_cast<u8*>(&value), sizeof(value));
                    else { if(wait_reg_mem->Reg() >= regs.reg_array.size()) throw std::runtime_error("invalid wait register"); value=regs.reg_array[wait_reg_mem->Reg()]; }
                    return wait_reg_mem->TestValue(value);
                };
                const u64* wait_addr = wait_reg_mem->Address<u64*>();
                if (!Core::HasGuestMemoryAccess() && vo_port && vo_port->IsVoLabel(wait_addr) &&"""
s=sub(s,old_wait,new_wait,"graphics WAIT boundary")
old_wait="while (!wait_reg_mem->Test(regs.reg_array)) {\n                    YIELD_GFX();"
s=sub(s,old_wait,"while (!test_wait()) {\n                    YIELD_GFX();","graphics WAIT loop")
old="""if (!memory->TryWriteBacking(address, &data, num_bytes)) {
                            memcpy(address, &data, num_bytes);
                        }"""
new="""if (Core::HasGuestMemoryAccess()) {
                            FastClearBridge::Scope scope(FastClearBridge::Operation::Eop);
                            if (!memory->TryWriteBacking(address, &data, num_bytes)) throw std::runtime_error("EOP rejected");
                        } else if (!memory->TryWriteBacking(address, &data, num_bytes)) {
                            memcpy(address, &data, num_bytes);
                        }"""
s=sub(s,old,new,"EOP callback")
save("liverpool.cpp",'#include "fastclear_memory.h"\n'+s)
(o/"audit.json").write_text(json.dumps(audit,indent=2))
