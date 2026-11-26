from pathlib import Path
import json,subprocess,struct
R=Path(__file__).resolve().parents[2];O=R/'out/t238';E=Path(__file__).parent/'evidence'
c=json.loads((E/'library.json').read_text())['command']
src=O/'target-abi.cpp'
src.write_text('#include "t238_profile_capture.h"'+chr(10)+'extern "C" { const unsigned long long t238_abi[] __attribute__((used,section(".t238abi"))) = {sizeof(Shader::Profile),alignof(Shader::Profile),sizeof(Shader::PersistentSrtInfo),alignof(Shader::PersistentSrtInfo),sizeof(size_t),sizeof(void*),offsetof(Shader::PersistentSrtInfo,program),offsetof(Shader::PersistentSrtInfo,walker_func),offsetof(Shader::PersistentSrtInfo,walker_func_size),offsetof(Shader::PersistentSrtInfo,flattened_bufsize_dw)}; }')
c[c.index('-c')+1]=str(src);c[c.index('-o')+1]=str(O/'target-abi.o')
subprocess.run(c,check=True)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy','-O','binary','--only-section=.t238abi',str(O/'target-abi.o'),str(O/'target-abi.bin')],check=True)
keys=['profile_size','profile_align','srt_size','srt_align','size_t_size','pointer_size','program_offset','walker_func_offset','walker_func_size_offset','flattened_bufsize_dw_offset']
(E/'target-abi.json').write_text(json.dumps(dict(zip(keys,struct.unpack('<10Q',(O/'target-abi.bin').read_bytes()))),indent=2))
