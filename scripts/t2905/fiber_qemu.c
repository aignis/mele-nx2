/* Exercise the actual Switch fiber_switch.o AAPCS64 swap under ARM64 Linux.
 * Does not emulate Horizon, Fiber::Create or Vulkan. No game inputs.
 */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <pthread.h>
typedef struct { uint64_t saved[10],fp,lr,sp,d[8]; } Context;
_Static_assert(sizeof(Context)==168,"production fiber Context layout");
extern void rex_fiber_swap(Context*,Context*);
void rex_fiber_trampoline(void) { abort(); }
typedef struct { Context caller,child; unsigned visits; } State;
static _Thread_local State* state;
static void child(void) {
  for (;;) { ++state->visits; rex_fiber_swap(&state->child,&state->caller); }
}
static void* check(void* unused) {
  (void)unused;
  State s={0}; state=&s;
  void* stack=aligned_alloc(16,128*1024); if(!stack) abort();
  s.child.sp=(uintptr_t)stack+128*1024; s.child.lr=(uintptr_t)child;
  for (unsigned i=1;i<=1000;i++) {
    volatile uint64_t canary=0x1122334455667788ull;
    rex_fiber_swap(&s.caller,&s.child);
    if(s.visits!=i || canary!=0x1122334455667788ull) abort();
  }
  free(stack); state=0; return 0;
}
int main(void) {
  pthread_t other; if(pthread_create(&other,0,check,0)) return 2;
  check(0); if(pthread_join(other,0)) return 3;
  puts("PASS actual Switch rex_fiber_swap: 1000 roundtrips x 2 Linux threads; ARM64 QEMU only");
  return 0;
}
