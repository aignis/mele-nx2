import argparse,json,subprocess,shutil,fcntl,os
from pathlib import Path
HERE=Path(__file__).resolve().parent
SYS=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot')
p=argparse.ArgumentParser();p.add_argument('output',type=Path);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
src=(HERE/'source/t196_buffer_diag.cpp').read_text();start=src.index('VKAPI_ATTR VkResult VKAPI_CALL allocate_trace(');end=src.index('\n}\n}',start)+2
(out/'allocate_body.h').write_text(src[start:end]+src[src.index('extern "C" int t514_budget_snapshot'):])
(out/'vk_mem_alloc.h').write_text("#pragma once\n#include <vulkan/vulkan.h>\ntypedef void* VmaAllocator;\ntypedef struct VmaDeviceMemoryCallbacks { void (*pfnAllocate)(VmaAllocator,uint32_t,VkDeviceMemory,VkDeviceSize,void*); void (*pfnFree)(VmaAllocator,uint32_t,VkDeviceMemory,VkDeviceSize,void*); void* pUserData; } VmaDeviceMemoryCallbacks;\n")
common=['-std=c++23','-O2','-pthread','-I'+str(HERE/'source'),'-I'+str(out),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(HERE/'budget_test.cpp')]
results=[]
lock=Path('/home/icasula/qemu-bank.lock').open('r+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);old=json.load(lock);assert not old.get('owner'),old
try:
 lock.seek(0);lock.truncate();json.dump(dict(owner='E1 121 admission',pid=os.getpid()),lock);lock.flush()
 for arch in ['host','arm64']:
  if arch=='host':cmd=['g++','-fsanitize=address,undefined','-fno-omit-frame-pointer']+common;prefix=[]
  else:
   lib=SYS/'usr/lib/aarch64-linux-gnu'
   cmd=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','-B/usr/lib/gcc-cross/aarch64-linux-gnu/13','-L/usr/lib/gcc-cross/aarch64-linux-gnu/13','--sysroot='+str(SYS),'-stdlib=libc++','-fexperimental-library','-nostdinc++','-isystem',str(SYS/'usr/lib/llvm-19/include/c++/v1'),'-L'+str(lib),'-Wl,-rpath-link,'+str(lib)]+common
   prefix=['qemu-aarch64-static','-cpu','neoverse-n2','-L',str(SYS),'-E','LD_LIBRARY_PATH='+str(lib)]
  cmd+=['-o',str(out/arch)];(out/(arch+'-command.json')).write_text(json.dumps(cmd,indent=2))
  with (out/(arch+'-build.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=90)
  q=subprocess.run(prefix+[str(out/arch)],capture_output=True,timeout=90);(out/(arch+'-run.log')).write_bytes(q.stdout+q.stderr);assert not q.returncode,(arch,q.returncode)
  results.append(dict(arch=arch,result='PASS',summary=q.stdout.decode().strip()));print(results[-1],flush=True)
finally:
 lock.seek(0);lock.truncate();json.dump(dict(owner=None,status='released'),lock);lock.flush()
(out/'result.json').write_text(json.dumps(results,indent=2))
