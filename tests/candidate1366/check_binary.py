"""Inspect emitted AArch64 instructions, relocations and embedded VkBufferCreateInfo."""
import json,struct,subprocess,argparse
from pathlib import Path
from build import PREFIX,sha
ap=argparse.ArgumentParser();ap.add_argument('--stage',type=Path,required=True);args=ap.parse_args();out=args.stage;receipt=json.loads((out/'receipt.json').read_text());obj=out/receipt['object']['member']
sec='.text._ZN6Vulkan8Instance12CreateDeviceEv'
for section,name in [(sec,'code.bin'),('.rodata','rodata.bin'),('.text._ZN6Vulkan8InstanceD2Ev','destructor.bin')]:subprocess.run([PREFIX+'objcopy','--dump-section',section+'='+str(out/name),str(obj)],check=True)
code=(out/'code.bin').read_bytes();data=(out/'rodata.bin').read_bytes();destructor=(out/'destructor.bin').read_bytes()
def ins(pc):return struct.unpack_from('<I',code,pc)[0]
def signed(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def branch(pc):return pc+signed((ins(pc)>>5)&0x3fff,14)*4
assert ins(0x1bb4)==0x36007f40 and branch(0x1bb4)==0x2b9c
assert ins(0x1bb0)==0x394002c0 # ldrb w0: relocation Guard1357::requested
# ON falls through: requirements pass and handle==0 reaches actual dispatch call.
for pc in [0x1bc0,0x1bcc,0x1bd4]:assert branch(pc)==0x2150
assert ins(0x1c20)==0xf940b744 # ldr x4,[x26,#360]: vkCreateBuffer
assert ins(0x1c5c)==0xd63f0080 # blr x4
assert ins(0x1c8c)==0xf90002a1 # str x1 to Guard1357::handle
assert ins(0x3794)==0xf942a742 and ins(0x37a0)==0xd63f0040 # BDA at dispatcher1352
assert ins(0x2ba8)==0x17fffd6d # OFF log then b215c; bypass create
assert 0x2ba8+signed(ins(0x2ba8)&0x3ffffff,26)*4==0x215c
assert ins(0x21b4)==0x94000000 # relocation CreateAllocator, after join
ci=data[464:520];assert len(ci)==56
assert struct.unpack_from('<I',ci,0)[0]==12
assert struct.unpack_from('<I',ci,16)[0]==1
assert struct.unpack_from('<Q',ci,24)[0]==0xf8000000
assert struct.unpack_from('<I',ci,32)[0]==0x20000
assert struct.unpack_from('<I',ci,36)[0]==0
assert struct.unpack_from('<I',destructor,0x174)[0]==0xd63f0060
assert struct.unpack_from('<I',destructor,0x16c)[0]==0xf940b843 # vkDestroyBuffer dispatcher368
assert struct.unpack_from('<I',destructor,0x178)[0]==0xf900027f # clear handle only at teardown
asm=(out/'create-device.asm').read_text()
assert '1bb0: R_AARCH64_LDST8_ABS_LO12_NC\tGuard1357::requested' in asm
assert '1bac: R_AARCH64_CALL26\tvk::detail::DispatchLoaderDynamic::init(vk::Device)' in asm
assert '21b4: R_AARCH64_CALL26\tVulkan::Instance::CreateAllocator()' in asm
# Certify that the indirect-call offsets match this compiler's actual Vulkan dispatcher layout.
p=out/'dispatch-layout.cpp';p.write_text('#include <vulkan/vulkan.hpp>\n#include <cstddef>\nstatic_assert(offsetof(vk::detail::DispatchLoaderDynamic,vkCreateBuffer)==360);\nstatic_assert(offsetof(vk::detail::DispatchLoaderDynamic,vkDestroyBuffer)==368);\nstatic_assert(offsetof(vk::detail::DispatchLoaderDynamic,vkGetBufferDeviceAddress)==1352);\n')
c=receipt['object']['command'].copy();c[c.index('-c')+1]=str(p);c[c.index('-o')+1]=str(out/'dispatch-layout.o');c[c.index('-MF')+1]=str(out/'dispatch-layout.d');subprocess.run(c,check=True)
report=dict(status='PASS',object_sha256=sha(obj),verification='Static executable-code proof from emitted AArch64 bytes and relocations; no console execution claimed',OFF='ldrb requested1bb0; tbz1bb4 ->2b9c log ->215c join ->21b4 allocator. Does not call create or BDA.',ON='requested1 passes prerequisites1bb8..1c14 -> createBuffer indirect call1c5c; embedded VkBufferCreateInfo: sparseBinding1,size0xF8000000,usageBDA0x20000. RC check1c64 and b.ne1c7c skips capture on failure.',VA='On success store handle1c8c and device1c90; when !lost query BDA37a0 using verified dispatcher offset1352.',retained='No destroy in guard initialization; handle stored globally. Instance destructor calls vkDestroyBuffer174 after vmaDestroyAllocator1c, clears handle178.',order='device creation -> dispatcher init1bac -> guard -> queues2164..21a8 -> CreateAllocator21b4. T351/stream occur after Instance constructor returns.',limitations='ON execution on OunceVK and reserved-window coverage remain unaccredited; this check closes code placement only.')
(out/'binary-check.json').write_text(json.dumps(report,indent=2));print('PASS binary control-flow and Vulkan layout')
