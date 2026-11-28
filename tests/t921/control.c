#include <stdint.h>
#include <assert.h>
#include <pthread.h>
uint8_t *guest; unsigned lift_fast_hle_calls; static int calls,checkpoints;
int me1_current_slot(void){return -1;}
uint64_t __real_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){calls++;return 0x123456789abcdef0ull;}
int __real_pthread_mutex_lock(pthread_mutex_t*m){return 17;}
int __real_pthread_mutex_unlock(pthread_mutex_t*m){return 23;}
void t899_flip(uint64_t f){assert(f==30||f==150);checkpoints++;}
extern uint64_t __wrap_hle_dispatch_frame(const char*,const uint64_t*,void*);
extern int __wrap_pthread_mutex_lock(pthread_mutex_t*),__wrap_pthread_mutex_unlock(pthread_mutex_t*);
extern void t886_flip_marker(uint64_t);
int main(void){uint64_t a[6]={0};assert(__wrap_pthread_mutex_lock(0)==17);assert(__wrap_pthread_mutex_unlock(0)==23);for(int i=0;i<20000;i++)assert(__wrap_hle_dispatch_frame("sceTest",a,0)==0x123456789abcdef0ull);assert(__wrap_pthread_mutex_lock(0)==17);assert(__wrap_pthread_mutex_unlock(0)==23);t886_flip_marker(30);t886_flip_marker(150);assert(calls==20000&&checkpoints==2);return 0;}
