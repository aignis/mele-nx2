/* Probe closes the -1/ABI-error ambiguity of the older memcmp result. */
#define main retained_core_main
#include "bank-switch.c"
#undef main
int main(void){
 guest=mmap(0,0xe0001000ULL,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 assert(!lift_patch_imports());lift_fast_trace_left=0;
 guest[0x2000]=65;guest[0x3000]=5;
 assert(call(0,0x2000,0x3000,1)==60);
 puts("PASS memcmp positive60 distinguishes ABI failure UINT64_MAX");return 0;
}
