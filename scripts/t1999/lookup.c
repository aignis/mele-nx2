#include <stdint.h>
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
void _fn_0x10(void){} void _fn_0x20(void){}
extern void *recomp_lookup_guest(uint64_t);
extern _Thread_local unsigned long recomp_lookup_calls;
extern int recomp_sample_enabled;
static _Thread_local unsigned samples;
void recomp_note_target(uint64_t rip,unsigned long calls){assert(rip==0x10&&calls==65536);samples++;}
static void *worker(void *arg){assert(!recomp_lookup_calls&&!samples);
 for(int i=0;i<65536;i++)assert(recomp_lookup_guest(0x10)==_fn_0x10);
 assert(recomp_lookup_calls==(recomp_sample_enabled?65536:0));
 assert(samples==(recomp_sample_enabled?1:0));
 assert(recomp_lookup_guest(0x20)==_fn_0x20&&!recomp_lookup_guest(0x15));
 return 0;
}
int main(void){for(int mode=0;mode<2;mode++){recomp_sample_enabled=mode;for(int round=0;round<4;round++){
 pthread_t t[8];for(int i=0;i<8;i++)assert(!pthread_create(t+i,0,worker,0));for(int i=0;i<8;i++)pthread_join(t[i],0);
 }}puts("PASS lookup 4194304 hits; OFF no writes; ON per-thread samples; TLS thread recreation; hits/misses");}
