"""Test the production cache reader using a cache produced by a real Vulkan replay."""
from pathlib import Path
import subprocess, sys
root = Path(__file__).resolve().parents[2]
cache = Path(sys.argv[1]).resolve()
s = (root / 'renderer/replay/me1_replay.cpp').read_text(encoding='utf8')
helper = s[s.index('struct ReplayCacheHeader'):s.index('// Vulkan instance + (Switch: VI surface)')]
test = r'''
#include <windows.h>
#include <io.h>
#include <vulkan/vulkan.h>
#include <vector>
#include <string>
#include <fstream>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <cassert>
static std::string id;
const char* gcn_recompiler_build_id() { return id.c_str(); }
''' + helper + r'''
int main(int argc,char** argv) {
 assert(argc==2); std::ifstream f(argv[1],std::ios::binary|std::ios::ate); assert(f);
 auto n=f.tellg(); assert(n>96); f.seekg(0); std::vector<char> original(static_cast<size_t>(n)); f.read(original.data(),n); assert(f);
 ReplayCacheHeader h{}; memcpy(&h,original.data(),sizeof(h)); id.assign(h.build,64);
 VkPhysicalDeviceProperties p{}; p.vendorID=h.vendor; p.deviceID=h.device; p.driverVersion=h.driver; memcpy(p.pipelineCacheUUID,h.uuid,16);
 const char* path="e2-cache-invalidation-test.tmp"; _putenv_s("ME1_PIPELINE_CACHE_PATH",path);
 auto write=[&](const std::vector<char>& b){FILE* o=fopen(path,"wb"); assert(o); assert(fwrite(b.data(),1,b.size(),o)==b.size()); assert(fclose(o)==0);};
 write(original); assert(cache_load(p).size()==original.size()-96);
 auto b=original; b[0]^=1; write(b); assert(cache_load(p).empty());
 b=original; b[12]^=1; write(b); assert(cache_load(p).empty());
 b=original; b[32]^=1; write(b); assert(cache_load(p).empty());
 b=original; b[100]^=1; write(b); assert(cache_load(p).empty());
 remove(path); puts("real cache invalidation PASS");
}
'''
out=root/'out/e2-cache-reader-test.cpp'; out.write_text(test,encoding='utf8')
clang=r'C:\Program Files\LLVM\bin\clang++.exe'; sdk=Path(r'C:\VulkanSDK\1.4.363.0')
exe=root/'out/e2-cache-reader-test.exe'
subprocess.run([clang,'-std=c++17','-D_CRT_SECURE_NO_WARNINGS','-I',str(sdk/'Include'),str(out),str(sdk/'Lib/vulkan-1.lib'),'-o',str(exe)],check=True)
subprocess.run([str(exe),str(cache)],cwd=root,check=True)
