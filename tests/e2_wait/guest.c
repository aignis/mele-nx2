typedef unsigned long long u64;
extern void mini_mark(const char *); extern void mini_exit(int);
extern int mini_thread_create(u64 *,void *,void *(*)(void *),void *),mini_thread_join(u64,void **);
extern int mini_screate(unsigned *,const char *,int,int,int,void *),mini_swait(int,int,void *),mini_ssignal(int,int);
extern int ev_create(u64 *,const char *,int,u64,void *),ev_wait(u64,u64,int,u64 *,void *),ev_set(u64,u64);
#ifndef BROKEN_SIGNAL
#define BROKEN_SIGNAL 0
#endif
static unsigned sem; static u64 ev,th,result; static volatile int which,ran;
static void *worker(void *x) { (void)x; ran=1; if (which==1 && BROKEN_SIGNAL != 1) mini_ssignal(sem,1); if (which==2 && BROKEN_SIGNAL != 2) ev_set(ev,4); return 0; }
static void check(int p,int n) { if(!p) { mini_mark("FAIL wait-contract"); mini_exit(n); } }
void _start(void) {
 check(mini_screate(&sem,0,0,0,1,0)==0,1); check(ev_create(&ev,0,0,0,0)==0,2);
 which=1; check(mini_thread_create(&th,0,worker,0)==0,3); check(mini_swait(sem,1,0)==0 && ran,4); check(mini_thread_join(th,0)==0,5);
 which=2; ran=0; check(mini_thread_create(&th,0,worker,0)==0,6); check(ev_wait(ev,4,1,&result,0)==0 && ran && result==4,7); check(mini_thread_join(th,0)==0,8);
 check((unsigned)mini_swait(sem,1,0)==0x8002003cU,9); result=99; check((unsigned)ev_wait(ev,8,1,&result,0)==0x8002003cU && result==4,10);
 mini_mark("PASS wait-contract"); mini_exit(0);
}
