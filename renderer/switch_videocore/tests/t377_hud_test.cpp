// SPDX-License-Identifier: GPL-3.0-or-later
// g++ -O2 -std=c++20 -I../include t377_hud_test.cpp -o /tmp/t377 && /tmp/t377
#include "t8_fps_hud.h"
#include <cassert>
#include <vector>
#include <iostream>
int main(){
 using namespace T8::FpsHud;
 assert(Percent(750000000,1000000000)==75);
 assert(Percent(2000000000,1000000000)==100);
 assert(Percent(1,0)==0);
 State s;
 std::vector<uint8_t> pixels(kStagingBytes);
 s.cpu_percent=75;s.gpu_percent=20;s.vma_valid=true;s.vma_mib=2140;
 const auto frame=[&](uint64_t t){return s.UpdateAndRasterize(t,{1280,720},VK_FORMAT_R8G8B8A8_UNORM,pixels.data());};
 assert(frame(1));assert(s.rasterized);
 for(unsigned i=1;i<60;++i){assert(frame(1+i*16666666ull));assert(!s.rasterized);}
 assert(frame(1000000001));assert(s.rasterized);
 assert(std::strstr(s.text,"CPU 75% | GPUw 20% | VMA 2140M"));
 assert(s.cached_rect.w<=1280);
 State missing;missing.UpdateAndRasterize(1,{1920,1080},VK_FORMAT_R8G8B8A8_UNORM,pixels.data());
 missing.UpdateAndRasterize(1000000001,{1920,1080},VK_FORMAT_R8G8B8A8_UNORM,pixels.data());
 assert(std::strstr(missing.text,"CPU --% | GPUw --% | VMA --M"));
 auto start=std::chrono::steady_clock::now();
 for(unsigned i=0;i<60000;++i)frame(1000000002ull+i*16666666ull);
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
 std::cout<<"PASS cadence=1Hz missing=-- bounds=720p cpu_ns_per_frame="<<ns/60000<<"\n";
}
