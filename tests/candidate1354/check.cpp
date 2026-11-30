#include "va1354.h"
#include <cassert>
#include <thread>
int main(){using namespace VA1354;
 auto a=Intersect(0xfdffff00,0x200,0x1000,true);assert(a.begin==0xfe000000&&a.end==0xfe000100&&a.guest_begin==0x1100&&a.guest_end==0x1200);
 assert(!Intersect(0xfdffff00,0x100,0,true).end);assert(!Intersect(0x100000000,128,0,true).end);
 a=Intersect(0xffffffff,UINT64_MAX,0x1000,true);assert(a.begin==0xffffffff&&a.end==0x100000000&&a.guest_end==0x1001);
 a=Intersect(0xfe000000,4,UINT64_MAX-1,true);assert(a.end==0xfe000004&&!a.guest_valid);
 a=Intersect(0xfe000000,128,0,false);assert(a.end&&!a.guest_valid);
 assert(!Intersect(UINT64_MAX-3,128,0,true).end);assert(!Intersect(0,UINT64_MAX,0,true).end);
 enabled=true;allocator_bda=true;assert(Eligible(0x20000,true));assert(!Eligible(0,true));assert(!Eligible(0x20000,false));lost=true;assert(!Eligible(0x20000,true));lost=false;
 Add(1,128,0xfe000000,42,4096,128,0x20000,true,true,"VMA");Guest(1,0x1000,true);auto gen=rows[0].generation;Retire(1);Add(1,128,0xfd000000,42,4096,128,0x20000,true,true,"VMA");assert(rows[0].generation>gen);
 std::thread t([]{for(int i=0;i<1000;i++)Guest(1,0x2000,true);});for(int i=0;i<1000;i++)Dump("test");t.join();
}
