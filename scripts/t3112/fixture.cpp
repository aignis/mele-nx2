#include "t3059_present.h"
#include <cassert>
#include <cstdio>
static uint64_t ticks;
static uint64_t Clock(){return ++ticks;}
int main(int argc,char** argv){
 assert(argc==2);T3059::Start(argv[1]);T3059::Mark();
 auto a=T3059::Begin(Clock);a.stage=5;
 T3059::Close();assert(T3059::closing&&!T3059::closed&&T3059::file&&T3059::used==0);
 uint64_t id;assert(!T3059::Boundary(&id));T3059::End(a,0);
 assert(T3059::closed&&!T3059::file&&T3059::used==1&&T3059::completed==1&&T3059::total_frames==1&&!T3059::dropped);
 assert(T3059::Boundary(&id)&&id==1);
 auto b=T3059::Begin(Clock);b.stage=5;assert(!b.recorded);T3059::End(b,0);
 T3059::Close();T3059::Stop();
 assert(T3059::closed&&!T3059::file&&T3059::used==1&&T3059::sequence==1&&T3059::total_frames==1&&T3059::completed==1&&!T3059::active&&!T3059::dropped);
 assert(T3059::Boundary(&id)&&id==1);puts("PASS inflight close drained once; later present excluded");
}
