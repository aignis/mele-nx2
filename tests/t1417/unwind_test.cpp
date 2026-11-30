#include <unwind.h>
#include <cassert>
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <cstdio>
struct Context {
 uint64_t reg[98]; void* cfa; void* ra; void* lsda; uint64_t bases[3];
 uint64_t flags, version, args_size; char by_value[98];
};
static_assert(offsetof(Context,flags)==832 && offsetof(Context,by_value)==856);
extern "C" uint64_t execute_stack_op(const unsigned char*,const unsigned char*,Context*,uint64_t);
static int destroyed,frames;
struct Guard { ~Guard(){++destroyed;} };
__attribute__((noinline)) static void nested() { Guard g; throw 17; }
static _Unwind_Reason_Code frame(_Unwind_Context* c,void*) { if(_Unwind_GetIP(c))++frames;return _URC_NO_REASON; }
__attribute__((noinline)) static void trace() { _Unwind_Backtrace(frame,nullptr); }
void unwind_test(const char* mode) {
 if(!strcmp(mode,"exceptions")) {
  try { Guard outer; try {nested();} catch(int n) { assert(n==17 && destroyed==1); throw; } }
  catch(int n) {assert(n==17 && destroyed==2);}
  trace();assert(frames>=4);printf("destructors=%d rethrow=17 backtrace_frames=%d\n",destroyed,frames);return;
 }
 Context c{};bool saved=strstr(mode,"saved") && !strstr(mode,"absent");
 if(saved) {c.flags=uint64_t(1)<<62;c.reg[46]=7;c.by_value[46]=1;}
 if(strstr(mode,"get")) { assert(_Unwind_GetGR(reinterpret_cast<_Unwind_Context*>(&c),46)==7);return; }
 unsigned char regx[]={0x90,46},bregx[]={0x92,46,3},literal[]={0x30};
 auto* e=strstr(mode,"regx") ? (strstr(mode,"bregx")?bregx:regx):literal;
 size_t n=e==literal?1:e==regx?2:3;
 uint64_t v=execute_stack_op(e,e+n,&c,0);
 assert(v==(e==literal?0:e==regx?7:10));
}
