from pathlib import Path
import subprocess,tempfile,re
r=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);(p/'common').mkdir();(p/'core').mkdir()
 (p/'common/types.h').write_text('#pragma once\n#include <cstdint>\nusing u8=uint8_t; using u64=uint64_t; using VAddr=uint64_t;\n')
 (p/'common/assert.h').write_text('#pragma once\n#include <cassert>\n#define ASSERT_MSG(cond,...) assert(cond)\n')
 (p/'core/memory.h').write_text('#pragma once\n#include <cstdint>\nnamespace Core { struct Memory { static Memory* Instance(){static Memory m; return &m;} bool IsValidMapping(uint64_t, uint64_t){return true;} }; }\n')
 source=(r/'renderer/switch_videocore/nro32/src/video_core/buffer_cache/buffer_cache.cpp').read_text()
 expr=re.search(r'ASSERT_MSG\((!T351::NeedsStaging\(offset,instance.StorageMinAlignment\(\)\)),\"unaligned image exceeds staging buffer\"\)',source).group(1)
 (p/'policy.h').write_text('inline bool accepts_large(uint64_t offset, uint64_t alignment) { struct I { uint64_t v; uint64_t StorageMinAlignment() const { return v; } } instance{alignment}; return '+expr+'; }\n')
 args=['g++','-std=c++20','-O2','-pthread','-I'+str(p),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash',str(r/'tests/t400/scanner.cpp'),'-l:libxxhash.so.0','-o',str(p/'test')]
 subprocess.run(args,check=True);subprocess.run([str(p/'test')],check=True)
print('PASS T400 scanner frame and alignment')
