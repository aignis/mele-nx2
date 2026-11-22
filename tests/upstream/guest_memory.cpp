#ifndef ME1_GUEST_MEMORY_HEADER
#define ME1_GUEST_MEMORY_HEADER "../../renderer/offscreen/guest_memory.h"
#endif
#include ME1_GUEST_MEMORY_HEADER
#include <array>
#include <cstdio>
#include <cstdlib>
#ifdef __SWITCH__
#include <switch.h>
#endif
#define CHECK(x) do { if (!(x)) { std::printf("FAIL line=%d\n",__LINE__); return 1; } } while(0)
int main() {
#ifdef __SWITCH__
 fsdevMountSdmc();
 if (!freopen("sdmc:/ME1-UPSTREAM-MEMORY.txt","w",stdout)) return 3;
 if (!freopen("sdmc:/ME1-UPSTREAM-MEMORY-error.txt","w",stderr)) return 3;
 setvbuf(stdout,nullptr,_IONBF,0);
#endif
 std::puts("UPSTREAM_MEMORY_BEGIN schema=1 video_core_submit=0");
 Me1::GuestMemory m;
 auto a=std::make_shared<std::vector<uint8_t>>(16384,0x11);
 auto b=std::make_shared<std::vector<uint8_t>>(16384,0x22);
 m.Map(0x10000,a); m.Map(0x14000,b);
 CHECK(reinterpret_cast<uintptr_t>(a->data())!=0x10000);
 std::array<uint8_t,8> src{1,2,3,4,5,6,7,8},dst{};
 CHECK(m.Write(0x13ffc,src.data(),8)); CHECK(m.Read(0x13ffc,dst.data(),8)); CHECK(src==dst);
 CHECK((*a)[16383]==4 && (*b)[0]==5);
 dst.fill(0xcc); CHECK(!m.Read(0x17ffc,dst.data(),8));
 for(auto v:dst) CHECK(v==0xcc);
 auto before=*b; CHECK(!m.Write(0x17ffc,src.data(),8)); CHECK(before==*b);
 CHECK(!m.Read(UINT64_MAX-3,dst.data(),8)); CHECK(!m.Write(0x10000,src.data(),0));
 bool rejected=false; try {m.Translate(0x13ffc,8);} catch(const std::runtime_error&) {rejected=true;} CHECK(rejected);
 rejected=false; try {m.Map(0x10001,b);} catch(const std::runtime_error&) {rejected=true;} CHECK(rejected);
 CHECK((*a)[0]==0x11 && (*b)[16383]==0x22);
 m.Map(0x30000,a); uint8_t alias=0x7b;
 CHECK(m.Write(0x30001,&alias,1)); CHECK(m.Translate(0x10001,1)[0]==alias);
 a.reset(); b.reset(); CHECK(m.Translate(0x10001,1)[0]==alias);
 std::puts("PASS nonidentity cross-page split-host read write no-partial overflow overlap sentinels");
}
