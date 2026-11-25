"""Generate a generation-guarded readback overlay; input is upstream f952 or the checked T37 dual overlay.

Only this translation unit is transformed. Callers must schedule it inside an
acknowledged GenerationDownloadExecutor job and wait for all callbacks to retire.
It deliberately rejects a legacy download invoked outside that contract.
"""
from pathlib import Path
import sys
source=Path(sys.argv[1]);out=Path(sys.argv[2]);s=source.read_text()
s=s.replace('#include "t8_guest_write_lease.h"','')
s='#include "t8_generation_readback.h"\n#include <optional>\n#ifdef T65_READBACK_TEST\nextern "C" int t65_without_ack(void);\nextern "C" void t65_copy_begin_hook(void);\nextern "C" void t65_copy_end_hook(void);\nextern "C" void t65_copy_failed(void);\n#endif\n'+s
signature='void BufferCache::DownloadBufferMemory(Buffer& buffer, VAddr device_addr, u64 size) {'
start=0;count=0
while (begin:=s.find(signature,start))>=0:
 level=1;body_start=begin+len(signature);end=body_start
 while level:
  if s[end]=='{':level+=1
  elif s[end]=='}':level-=1
  end+=1
 body=s[body_start:end-1]
 body=body.replace('    T8::GuestWriteLease lease(device_addr, size);\n','')
 body=body.replace('    const auto write_data = [&]() {','    const VAddr buffer_addr = buffer.CpuAddr();\n    auto write_data = [this, copies = std::move(copies), buffer_addr, offset, download, device_addr, size] {')
 # The asynchronous callback must own all descriptors and scalar offsets.
 assert body.count('copies = std::move(copies), buffer_addr, offset, download, device_addr, size')==1
 body=body.replace(', size, lease = std::move(lease)] {',', size, transaction = std::move(transaction)] {').replace(', size] {',', size, transaction = std::move(transaction)] {')
 callback=body.index('    auto write_data = [')
 body=body[:callback]+body[callback:].replace('buffer.CpuAddr() + copy.srcOffset','buffer_addr + copy.srcOffset')
 copy_start=body.index('        auto* memory = Core::Memory::Instance();',callback)
 marker='        memory_tracker->UnmarkRegionAsGpuModified(device_addr, size);'
 copy_end=body.index(marker,copy_start)+len(marker)
 operations=body[copy_start:copy_end]
 body=body[:copy_start]+"""#ifdef T65_READBACK_TEST
        try { t65_copy_begin_hook();
#endif
        const auto perform = [&] {
"""+operations+"""
        };
        if(transaction) transaction->Copy(perform); else perform();
#ifdef T65_READBACK_TEST
        t65_copy_end_hook();
        }catch(...){t65_copy_failed();}
#endif"""+body[copy_end:]
 tail=body.index('\n    };',copy_start)+len('\n    };')
 old=body[tail:]
 assert ('scheduler.DeferOperation(write_data);' in old or 'Keep async entry points synchronous' in old),old
 body=body[:tail]+"""
    if constexpr(async) {
        scheduler.DeferPriorityOperation(std::move(write_data));
        scheduler.Flush();
    } else {
        scheduler.Finish();
        write_data();
    }
"""
 # Acquire before mutating dirty ranges or mapping a download allocation.
 body="""
    std::optional<T8::GenerationReadback> transaction;
#ifdef T65_READBACK_TEST
    if(!t65_without_ack())
#endif
    transaction.emplace();
"""+body
 replacement=signature+body+'}'
 s=s[:begin]+replacement+s[end:];start=begin+len(replacement);count+=1
assert count in (1,2),count
assert 'lease = std::move(lease)' not in s
out.parent.mkdir(parents=True,exist_ok=True);out.write_text(s)
print('generation readback functions',count)
