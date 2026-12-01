from pathlib import Path
import subprocess,json,time,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/132-cpu-memory-probe-prepared');I=O.parent/'132-cpu-memory-probe';B=Path('/home/icasula/e2-t1577-compose132/runtime/switch/build-132-standalone')
cmds=[['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=c++23','-O2','-fno-builtin-memcpy','-mcpu=cortex-a78c+crypto','-mtp=soft','-fno-exceptions','-fno-rtti','-c',str(I/'source/check.cpp'),'-o',str(B/'qemu-copy.o')],['aarch64-linux-gnu-gcc','-static',str(B/'qemu-copy.o'),'-o',str(B/'qemu-copy')],['qemu-aarch64-static','-cpu','max',str(B/'qemu-copy')]]
results=[]
for cmd in cmds:
 start=time.monotonic();r=subprocess.run(cmd,capture_output=True,text=True,timeout=60);results.append(dict(command=cmd,returncode=r.returncode,seconds=time.monotonic()-start,stdout=r.stdout,stderr=r.stderr));(O/'qemu-results.json').write_text(json.dumps(dict(results=results,scope='AArch64 copy helper, 64 MiB exact comparison and corruption detection; no Horizon startup, SD, Vulkan, host cache coherency, watchdog or bandwidth acceptance. Host sanitizer checks reused from producer, not rerun.'),indent=2));assert r.returncode==0,r.stderr
print('QEMU 64MiB copy/corruption PASS')
