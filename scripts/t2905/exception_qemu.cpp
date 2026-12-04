#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
static int destroyed=0,caught=0;
struct Guard { ~Guard(){__atomic_add_fetch(&destroyed,1,__ATOMIC_SEQ_CST);} };
__attribute__((noinline)) static void raise(){Guard g;throw 42;}
static void* test(void*){try{raise();abort();}catch(int v){if(v!=42)abort();__atomic_add_fetch(&caught,1,__ATOMIC_SEQ_CST);}return 0;}
int main(){pthread_t t;if(pthread_create(&t,0,test,0))return 2;test(0);if(pthread_join(t,0))return 3;if(destroyed!=2||caught!=2)return 4;puts("PASS throw/catch 42, destructor unwound exactly once on each of two ARM64 threads");return 0;}
