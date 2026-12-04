#include "t3059_present.h"
#include <cassert>
static uint64_t ticks;
static uint64_t Clock(){return ++ticks;}
int main(int argc,char** argv){
 assert(argc==2);uint64_t id=999;
 assert(!T3059::Boundary(&id));T3059::Start(argv[1]);
 assert(T3059::Boundary(&id)&&id==0);
 auto a=T3059::Begin(Clock);assert(!T3059::Boundary(&id));
 a.stage=5;T3059::End(a,0);assert(T3059::Boundary(&id)&&id==1);
 uint64_t before=id;auto b=T3059::Begin(Clock);b.stage=5;T3059::End(b,0);
 assert(T3059::Boundary(&id)&&before!=id); // crossing detected by sampler
 T3059::dropped=1;assert(!T3059::Boundary(&id));T3059::dropped=0;
 auto c=T3059::Begin(Clock);c.stage=2;T3059::End(c,-5);
 assert(!T3059::Boundary(&id));T3059::Stop();assert(!T3059::Boundary(&id));
}
