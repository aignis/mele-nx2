#include "t3059_present.h"
#include <cassert>
#include <cstdio>
static uint64_t ticks;
static uint64_t Clock(){return ++ticks;}
int main(int argc,char** argv){
 assert(argc==2);T3059::Start(argv[1]);uint64_t id=0;
 for(unsigned i=1;i<=40000;++i){auto f=T3059::Begin(Clock);f.stage=5;T3059::End(f,0);}
 assert(T3059::Capacity==40000 && T3059::used==40000 && T3059::dropped==0);
 assert(T3059::Boundary(&id) && id==40000);
 auto f=T3059::Begin(Clock);f.stage=5;T3059::End(f,0);
 assert(!T3059::Boundary(&id) && id==40001 && T3059::dropped==1);
 // Persisted marker happens now, after saturation; simulate the next 105 seconds.
 for(unsigned i=0;i<2100;++i){auto f=T3059::Begin(Clock);f.stage=5;T3059::End(f,0);assert(!T3059::Boundary(&id));}
 assert(T3059::used==40000 && T3059::dropped==2101 && id==42101);
 T3059::Stop();std::puts("PASS capacity40000, boundary valid at40000, invalid from40001; mark after40001; retained40000 dropped2101");
}
