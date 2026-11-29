#include "hooks.h"
#include "arena.h"
#include <cstddef>
#include <cstdint>
#include <limits>
// Link only for the isolated probe: --wrap malloc,calloc,realloc,aligned_alloc,free,nvIoctl2,nvIoctl3.
// The existing nvIoctl channel tap must also call slm_t1149_ioctl before forwarding.
extern "C" {
void* __real_malloc(size_t);
void* __real_calloc(size_t,size_t);
void* __real_realloc(void*,size_t);
void* __real_aligned_alloc(size_t,size_t);
void __real_free(void*);
uint32_t __real_nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t);
uint32_t __real_nvIoctl3(uint32_t,uint32_t,void*,void*,size_t);
static uint64_t Charge(size_t bytes){
 if(bytes>UINT64_MAX-127){SlmHooks::Fault(40);return UINT64_MAX;}
 return (uint64_t(bytes)+127)&~uint64_t(63); // >= 64 B allocator header/rounding allowance.
}
#if defined(__SWITCH__) || defined(SLM_ARENA_TEST)
// Tail trampoline: preserve the allocator caller's original SP and return PC.
// No register beyond the ordinary AAPCS64 volatile argument registers is changed.
asm(".text\n.balign 4\n.global __wrap_malloc\n.type __wrap_malloc,%function\n__wrap_malloc:\nmov x1,sp\nmov x2,x30\nb slm_t1166_malloc\n.size __wrap_malloc,.-__wrap_malloc\n");
void* slm_t1166_malloc(size_t bytes,const void* stack,const void* pc){
 if(!SlmHooks::Active())return __real_malloc(bytes);
 int token=SlmArena::BeforeMalloc(bytes,stack,pc);if(token<0)return nullptr;
 auto c=Charge(bytes);if(!SlmHooks::Admit(c)){SlmArena::AfterMalloc(token,nullptr);return nullptr;}
 void* p=__real_malloc(bytes);SlmHooks::Allocated(p,c);SlmArena::AfterMalloc(token,p);return p;
}
#else
void* __wrap_malloc(size_t bytes){if(!SlmHooks::Active())return __real_malloc(bytes);auto c=Charge(bytes);if(!SlmHooks::Admit(c))return nullptr;void* p=__real_malloc(bytes);SlmHooks::Allocated(p,c);return p;}
#endif
void* __wrap_calloc(size_t n,size_t bytes){if(!SlmHooks::Active())return __real_calloc(n,bytes);if(bytes&&n>SIZE_MAX/bytes){SlmHooks::Fault(41);return nullptr;}auto c=Charge(n*bytes);if(!SlmHooks::Admit(c))return nullptr;void* p=__real_calloc(n,bytes);SlmHooks::Allocated(p,c);return p;}
void* __wrap_aligned_alloc(size_t a,size_t bytes){
 if(!SlmHooks::Active())return __real_aligned_alloc(a,bytes);
 if(a>SIZE_MAX-bytes){SlmHooks::Fault(42);return nullptr;}auto c=Charge(bytes+a);if(!SlmHooks::Admit(c))return nullptr;void* p=__real_aligned_alloc(a,bytes);SlmHooks::Allocated(p,c);return p;
}
void* __wrap_realloc(void* old,size_t bytes){
 if(!SlmHooks::Active())return __real_realloc(old,bytes);
 // Do not change realloc(p,0)'s native semantics. Probe forbids this ambiguous ownership case.
 if(old&&!bytes){SlmHooks::Fault(43);return nullptr;}
 auto c=Charge(bytes);if(!SlmHooks::Admit(c))return nullptr;void* p=__real_realloc(old,bytes);
 if(p)SlmHooks::Freed(old);SlmHooks::Allocated(p,c);return p;
}
void __wrap_free(void* p){__real_free(p);SlmHooks::Freed(p);}
int slm_t1149_before_ioctl2(uint32_t fd,uint32_t request,const void* control,const void* in,size_t size){return SlmHooks::BeforeSubmit(request,control,in,size,fd);}
void slm_t1149_after_ioctl2(uint32_t result){SlmHooks::AfterSubmit(result);}
void slm_t1149_after_ioctl(uint32_t result){if(SlmHooks::Active()&&result)SlmHooks::Fault(44);}
int slm_t1149_before_ioctl(uint32_t request){return !SlmHooks::Active()||(SlmHooks::Good()&&request!=0xc018481b);}
uint32_t __wrap_nvIoctl3(uint32_t fd,uint32_t request,void* control,void* out,size_t size){
 if(SlmHooks::Active()&&(!SlmHooks::Good()||request==0xc018481b))return 0xf601;
 uint32_t result=__real_nvIoctl3(fd,request,control,out,size);slm_t1149_after_ioctl(result);return result;
}
int slm_t1149_good(){return SlmHooks::Good();}
}
