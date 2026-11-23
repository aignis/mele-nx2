import subprocess,pathlib,json,hashlib
s=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/combined-hle-stall-review-v1'); nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';data=subprocess.check_output([nm,'-an',str(s/'candidate.elf')]); expected=(s/'hle-imports/elf-symbols.txt').read_bytes();print('actual nm identical:',data==expected); assert data==expected
for n in [b'threadPause',b'threadResume',b'threadDumpContext',b'svcDebugActiveProcess',b'svcGetThreadContext3']: print(n.decode(),'present=',n in data)
obj='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
for symbol,find in [('main','__lift_stall_observer_sample_veneer'),('lift_stall_observer_sample','lift_hle_observer_read'),('host_shim_hit','lift_hle_observer_enter')]:
 a=subprocess.check_output([obj,'-d','--disassemble='+symbol,str(s/'candidate.elf')]).decode();print(symbol,'contains',find,find in a)
