#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef LIFT_DIRECTED_BANK
extern uint8_t *guest;
#else
uint8_t *guest;
int lift_arena_map(void){return 0;} long lift_arena_load_image(const char*p){(void)p;return 0;} void lift_arena_init_state(void){}
#endif
void me1_threads_init(uint64_t);int me1_thread_create(uint64_t,uint64_t);void me1_switch_to(int);void me1_yield(void);int me1_thread_join(int);void lift_hle_enter(void);void lift_hle_leave(void);
static unsigned fails,checks;
static uint64_t getcr(void){uint64_t x;__asm__ volatile("mrs %0,fpcr":"=r"(x));return x;}
static uint64_t getsr(void){uint64_t x;__asm__ volatile("mrs %0,fpsr":"=r"(x));return x;}
static void setfp(uint64_t c,uint64_t s){__asm__ volatile("msr fpcr,%0\nmsr fpsr,%1"::"r"(c),"r"(s):"memory");}
static void observe(unsigned who,const char*site,uint64_t cr,uint64_t sr){uint64_t c=getcr(),s=getsr();++checks;int ok=c==cr&&s==sr;if(!ok)++fails;printf("OBS fiber=%u site=%s cr=%llx sr=%llx expected=%llx/%llx %s\n",who,site,(unsigned long long)c,(unsigned long long)s,(unsigned long long)cr,(unsigned long long)sr,ok?"PASS":"FAIL");}
__attribute__((noinline)) static void hle(void){lift_hle_enter();me1_yield();lift_hle_leave();}
uint64_t fp_worker(uint64_t who){uint64_t cr=who==1?0x400000:0x800000,sr=who==1?1:2;for(unsigned n=0;n<4;n++){setfp(cr,sr);me1_yield();observe(who,"yield",cr,sr);setfp(cr,sr);hle();observe(who,"hle",cr,sr);}return 0;}

#ifndef LIFT_DIRECTED_BANK
void *recomp_lookup_guest(uint64_t rip){(void)rip;return (void*)fp_worker;}
uint64_t call_guest_thread(uint64_t fn,uint64_t b,uint64_t sp,uint64_t fs,uint64_t arg){(void)b;(void)sp;(void)fs;return ((uint64_t(*)(uint64_t))(uintptr_t)fn)(arg);}

#endif
int run_test(void){guest=calloc(1,
#ifdef LIFT_DIRECTED_BANK
0x8000000
#else
65536
#endif
);if(!guest)return 9;me1_threads_init(0x1000);int a=me1_thread_create(1,1),b=me1_thread_create(2,2);if(a<0||b<0)return 8;setfp(0xc00000,0x10);me1_switch_to(a);observe(0,"switch",0xc00000,0x10);for(unsigned i=0;i<18;i++){me1_yield();observe(0,"yield",0xc00000,0x10);}me1_thread_join(a);me1_thread_join(b);observe(0,"join",0xc00000,0x10);free(guest);printf("FP_FIBERS checks=%u failures=%u\n",checks,fails);return (fails||checks!=36)?1:0;}
int caller_probe(void); int caller_registers_ok;
int main(void){uint64_t c=getcr(),s=getsr();int rc=caller_probe();setfp(c,s);printf("CALLER_REGISTERS preserved=%d result=%d\n",caller_registers_ok,rc);return rc;}
