#include "provider.h"
#ifdef BANK_BODY
#include BANK_BODY
#elif defined(PER_OBJECT)
#include "candidate.inc"
#else
#include "baseline.inc"
#endif
static void bank_object_lock(int id){(void)id;lift_mutex_lock(&sema_lock);}
static void bank_object_unlock(int id){(void)id;lift_mutex_unlock(&sema_lock);}
static void reset_trace(void){pthread_mutex_lock(&observer_lock);trace_n=nodes_n=0;pthread_mutex_unlock(&observer_lock);}
static int pending(int id){int n=0;for(SemaWaiter*w=g_semas[id].waiters;w;w=w->next)n++;return n;}
static void wait_pending(int id,int n){uint64_t end=wait_deadline(3000000000ull);for(;;){bank_object_lock(id);int ok=pending(id)==n;bank_object_unlock(id);if(ok)return;check(wait_left(end)!=0);sched_yield();}}
typedef struct {int id,need,slot,result;uint32_t timeout;atomic_int done;int infinite;} Arg;
static void *worker(void*p){Arg*a=p;g_current_idx=a->slot;lift_preemptive_mode=1;a->result=me1_sema_wait_full(a->id,a->need,a->infinite?NULL:&a->timeout,4);atomic_store(&a->done,1);return NULL;}
static void start(pthread_t*t,Arg*a,int id,int need,int slot){*a=(Arg){.id=id,.need=need,.slot=slot,.timeout=5000000};check(!pthread_create(t,NULL,worker,a));}
static void done(Arg*a){uint64_t end=wait_deadline(1000000000ull);while(!atomic_load(&a->done)&&wait_left(end))sched_yield();check(atomic_load(&a->done));}
static void join(pthread_t t,Arg*a,int result){check(!pthread_join(t,NULL));check(a->result==result);hashval(a->result);}
static void spurious(int id){lift_mutex_lock(&sema_lock);
#ifdef PER_OBJECT
 if(sema_cond_ready[id])lift_cond_broadcast(&sema_changed[id]);
#else
 (void)id;if(sema_cond_ready)lift_cond_broadcast(&sema_changed);
#endif
 lift_mutex_unlock(&sema_lock);}
static void sequential(void){
 for(int fifo=0;fifo<2;fifo++)for(int pri=0;pri<8;pri++)for(int a=1;a<=3;a++)for(int b=1;b<=3;b++)for(int c=1;c<=3;c++)for(int tokens=0;tokens<=9;tokens++){
  reset_trace();int id=me1_sema_create_ex(0,20,fifo);check(id==1);SemaWaiter w[3];int needs[]={a,b,c},order[]={0,1,2};
  for(int i=0;i<3;i++){w[i]=(SemaWaiter){NULL,needs[i],(pri>>i)&1,SEMA_PENDING};g_current_idx=i;sema_add_waiter(id,&w[i]);bank_enqueue(&w[i],id);}
  if(!fifo)for(int i=1;i<3;i++){int v=order[i],k=i;while(k>0&&w[order[k-1]].priority>w[v].priority){order[k]=order[k-1];k--;}order[k]=v;}
  int left=tokens,expected[3],n=0;for(int i=0;i<3;i++){int k=order[i];if(needs[k]<=left){left-=needs[k];expected[n++]=k;}}
  check(me1_sema_signal_n(id,tokens)==0);check(trace_n==n);for(int i=0;i<n;i++){check(trace[i]==expected[i]);hashval(trace[i]);}check(g_semas[id].count==left);hashval(left);
  for(int i=0;i<3;i++){int granted=0;for(int k=0;k<n;k++)granted|=expected[k]==i;check(w[i].result==(granted?0:1));}
  int q;check(!me1_sema_cancel(id,-1,&q));check(q==3-n);check(g_semas[id].count==0);check(!me1_sema_delete(id));
 }
}
static void mixed_progress(void){reset_trace();int id=me1_sema_create_ex(0,10,1);Arg a,b;pthread_t x,y;start(&x,&a,id,2,0);wait_pending(id,1);start(&y,&b,id,1,1);wait_pending(id,2);check(!me1_sema_signal_n(id,1));done(&b);check(!atomic_load(&a.done));join(y,&b,0);check(!me1_sema_delete(id));join(x,&a,SCE_SEMA_EACCES);}
static void reuse(void){for(int grant=0;grant<3;grant++){reset_trace();int id=me1_sema_create_ex(0,10,1);Arg old,fresh;pthread_t a,b;atomic_store(&delay_release,0);atomic_store(&delay_entered,0);atomic_store(&delay_slot,2);start(&a,&old,id,1,2);wait_pending(id,1);if(grant==1)check(!me1_sema_signal_n(id,1));else if(grant==2){int n;check(!me1_sema_cancel(id,0,&n));check(n==1);}else check(!me1_sema_delete(id));uint64_t end=wait_deadline(3000000000ull);while(!atomic_load(&delay_entered)&&wait_left(end))sched_yield();check(atomic_load(&delay_entered));if(grant)check(!me1_sema_delete(id));int newer=me1_sema_create_ex(0,10,0);check(newer==id);start(&b,&fresh,newer,2,3);wait_pending(newer,1);check(!me1_sema_signal_n(newer,2));done(&fresh);join(b,&fresh,0);atomic_store(&delay_release,1);join(a,&old,grant==1?0:grant==2?SCE_SEMA_ECANCELED:SCE_SEMA_EACCES);atomic_store(&delay_slot,-1);check(g_semas[id].count==0);check(!me1_sema_delete(id));}}
static void stress(void){for(int round=0;round<80;round++){reset_trace();int ids[8];Arg a[8];pthread_t t[8];for(int i=0;i<8;i++){ids[i]=me1_sema_create_ex(0,10,i&1);start(&t[i],&a[i],ids[i],1+i%3,i);wait_pending(ids[i],1);}for(int i=0;i<8;i++)spurious(ids[i]);for(int i=0;i<8;i++){int mode=(round+i)%3;if(mode==0)check(!me1_sema_signal_n(ids[i],1+i%3));if(mode==1){int n;check(!me1_sema_cancel(ids[i],4,&n));check(n==1);}if(mode==2)check(!me1_sema_delete(ids[i]));}for(int i=0;i<8;i++){int mode=(round+i)%3;join(t[i],&a[i],mode==0?0:mode==1?SCE_SEMA_ECANCELED:SCE_SEMA_EACCES);if(mode!=2){check(g_semas[ids[i]].count==(mode==1?4:0));check(!me1_sema_delete(ids[i]));}}}}
static void deadlines(void){reset_trace();int id=me1_sema_create_ex(0,10,1);uint32_t us=0;check(me1_sema_wait_full(id,1,&us,1)==SCE_SEMA_ETIMEDOUT);check(us==0);us=20000;uint64_t before=wait_now_ns();check(me1_sema_wait_full(id,1,&us,1)==SCE_SEMA_ETIMEDOUT);check(wait_now_ns()-before>=19000000);check(us==0);check(!me1_sema_signal_n(id,1));us=20000;check(!me1_sema_wait_full(id,1,&us,1));check(us==20000);check(me1_sema_poll(id,1)==SCE_SEMA_EBUSY);check(wait_deadline(UINT64_MAX)==UINT64_MAX);check(wait_left(UINT64_MAX)==UINT64_MAX);lift_preemptive_mode=0;us=123;check(me1_sema_wait_full(id,1,&us,2)==SCE_SEMA_ETIMEDOUT);check(us==123);lift_preemptive_mode=1;check(!me1_sema_delete(id));
 for(int k=0;k<100;k++){reset_trace();id=me1_sema_create_ex(0,10,1);Arg a={.id=id,.need=1,.slot=4,.timeout=1000};pthread_t t;check(!pthread_create(&t,NULL,worker,&a));if(k%2)usleep(1200);else sched_yield();int mode=k%3;if(mode==0)check(!me1_sema_signal_n(id,1));if(mode==1){int n;check(!me1_sema_cancel(id,0,&n));}if(mode==2)check(!me1_sema_delete(id));check(!pthread_join(t,NULL));if(mode==0){check(a.result==0||a.result==SCE_SEMA_ETIMEDOUT);check(g_semas[id].count==(a.result==0?0:1));}else if(mode==1)check(a.result==SCE_SEMA_ECANCELED||a.result==SCE_SEMA_ETIMEDOUT);else check(a.result==SCE_SEMA_EACCES||a.result==SCE_SEMA_ESRCH||a.result==SCE_SEMA_ETIMEDOUT);if(a.result)check(a.timeout==0);if(mode!=2)check(!me1_sema_delete(id));}
}
static void spurious_check(void){reset_trace();int id=me1_sema_create_ex(0,10,1);Arg a;pthread_t t;start(&t,&a,id,1,7);wait_pending(id,1);lift_mutex_lock(&sema_lock);uint64_t before=native_wait_returns;lift_mutex_unlock(&sema_lock);spurious(id);uint64_t end=wait_deadline(1000000000ull);for(;;){lift_mutex_lock(&sema_lock);int woke=native_wait_returns>before;if(woke)check(pending(id)==1);lift_mutex_unlock(&sema_lock);if(woke)break;check(wait_left(end)!=0);sched_yield();}check(!me1_sema_signal_n(id,1));done(&a);join(t,&a,0);check(!me1_sema_delete(id));}
static int fake_id,fake_cancel;
static void clock_action(void){if(fake_cancel){int n;check(!me1_sema_cancel(fake_id,0,&n));check(n==1);}else check(!me1_sema_signal_n(fake_id,1));}
static void clock_tests(void){for(int mode=0;mode<4;mode++){reset_trace();fake_id=me1_sema_create_ex(0,10,1);fake_now=100;fake_clock=1;fake_steps=0;fake_at=mode==0?0:mode==3?3:2;fake_cancel=mode==2;fake_action=clock_action;uint32_t us=5000;int rc=me1_sema_wait_full(fake_id,1,&us,1);check(rc==(mode==0?SCE_SEMA_ETIMEDOUT:mode==2?SCE_SEMA_ECANCELED:0));check(us==(mode==1?1000:0));hashval(rc);hashval(us);fake_clock=0;check(!me1_sema_delete(fake_id));}reset_trace();int id=me1_sema_create_ex(1,10,1);uint32_t us=UINT32_MAX;check(!me1_sema_wait_full(id,1,&us,1));check(us==UINT32_MAX);check(!me1_sema_delete(id));}
static uint64_t isolated_target_wake_requests;
static void isolated(void){reset_trace();int ids[8];Arg a[8];pthread_t t[8];for(int i=0;i<8;i++){ids[i]=me1_sema_create_ex(0,10,1);a[i]=(Arg){.id=ids[i],.need=1,.slot=i,.infinite=1};check(!pthread_create(&t[i],NULL,worker,&a[i]));wait_pending(ids[i],1);}uint64_t before=synthetic_sleepers_notified;check(!me1_sema_signal_n(ids[0],1));isolated_target_wake_requests=synthetic_sleepers_notified-before;
#ifdef PER_OBJECT
 check(isolated_target_wake_requests==1);
#else
 check(isolated_target_wake_requests==8);
#endif
 done(&a[0]);join(t[0],&a[0],0);check(!me1_sema_delete(ids[0]));for(int i=1;i<8;i++){int n;check(!me1_sema_cancel(ids[i],0,&n));check(n==1);join(t[i],&a[i],SCE_SEMA_ECANCELED);check(!me1_sema_delete(ids[i]));}}
static void capacity(void){int ids[511];for(int i=0;i<511;i++){ids[i]=me1_sema_create_ex(0,1,1);check(ids[i]==i+1);}check(me1_sema_create_ex(0,1,1)==-1);for(int i=0;i<511;i++)check(!me1_sema_delete(ids[i]));}
/* Native completion condition keeps the main thread asleep during each grant.
 * Eight waiters on independent IDs, round-robin target. Same global mutex. */
static pthread_mutex_t perf_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t perf_done=PTHREAD_COND_INITIALIZER;
static int perf_completed;
static void *perf_worker(void *p){Arg *a=p;g_current_idx=a->slot;for(;;){int rc=me1_sema_wait_full(a->id,1,NULL,0);if(rc==SCE_SEMA_ECANCELED)break;assert(rc==0);pthread_mutex_lock(&perf_lock);perf_completed++;pthread_cond_signal(&perf_done);pthread_mutex_unlock(&perf_lock);}return NULL;}
static uint64_t cpu_ns(void){struct timespec t;assert(!clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t));return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int perf(void){perf_mode=1;int ids[8];Arg a[8];pthread_t t[8];for(int i=0;i<8;i++){ids[i]=me1_sema_create_ex(0,10,1);a[i]=(Arg){.id=ids[i],.slot=i};check(!pthread_create(&t[i],NULL,perf_worker,&a[i]));wait_pending(ids[i],1);}
 uint64_t begin=cpu_ns(),wall=wait_now_ns();
 for(int k=0;k<4000;k++){int id=ids[k%8];wait_pending(id,1);pthread_mutex_lock(&perf_lock);check(!me1_sema_signal_n(id,1));while(perf_completed<=k)check(!pthread_cond_wait(&perf_done,&perf_lock));pthread_mutex_unlock(&perf_lock);}
 uint64_t cpu=cpu_ns()-begin;wall=wait_now_ns()-wall;
 lift_mutex_lock(&sema_lock);uint64_t returns=native_wait_returns,eligible=synthetic_sleepers_notified;lift_mutex_unlock(&sema_lock);
 for(int i=0;i<8;i++){wait_pending(ids[i],1);int n;check(!me1_sema_cancel(ids[i],0,&n));check(n==1);check(!pthread_join(t[i],NULL));check(!me1_sema_delete(ids[i]));}
 printf("{\"grants\":4000,\"cpu_ns\":%llu,\"wall_ns\":%llu,\"wait_returns\":%llu,\"eligible_sleepers\":%llu}\n",(unsigned long long)cpu,(unsigned long long)wall,(unsigned long long)returns,(unsigned long long)eligible);return 0;}

/* T2477 extensions. Worker assertions are local (check() is main-thread only). */
enum { CREATORS=16, ATTEMPTS=40 };
typedef struct {int slot,ids[ATTEMPTS];uint64_t gens[ATTEMPTS];pthread_barrier_t *barrier;} Creator;
static void *create_many(void *p){Creator *a=p;g_current_idx=a->slot;pthread_barrier_wait(a->barrier);for(int k=0;k<ATTEMPTS;k++){int id=me1_sema_create_ex(1+a->slot%3,10,a->slot&1);a->ids[k]=id;if(id>0){bank_object_lock(id);assert(g_semas[id].used);assert(g_semas[id].count==1+a->slot%3);assert(g_semas[id].fifo==(a->slot&1));assert(g_semas[id].max==10);assert(g_semas[id].init==1+a->slot%3);assert(g_semas[id].waiters==NULL);a->gens[k]=g_semas[id].generation;bank_object_unlock(id);}}return NULL;}
static void *delete_many(void *p){Creator *a=p;g_current_idx=a->slot;pthread_barrier_wait(a->barrier);for(int k=0;k<ATTEMPTS;k++)if(a->ids[k]>0)assert(!me1_sema_delete(a->ids[k]));return NULL;}
static void concurrent_capacity(void){uint64_t previous_max=0;for(int round=0;round<3;round++){Creator a[CREATORS]={0};pthread_t t[CREATORS];pthread_barrier_t barrier;check(!pthread_barrier_init(&barrier,NULL,CREATORS+1));for(int i=0;i<CREATORS;i++){a[i].slot=i;a[i].barrier=&barrier;check(!pthread_create(&t[i],NULL,create_many,&a[i]));}pthread_barrier_wait(&barrier);for(int i=0;i<CREATORS;i++)check(!pthread_join(t[i],NULL));int seen[512]={0},success=0,failed=0;uint64_t gens[511],maximum=previous_max;for(int i=0;i<CREATORS;i++)for(int k=0;k<ATTEMPTS;k++){int id=a[i].ids[k];if(id<0){check(id==-1);failed++;continue;}check(id>0&&id<512);check(!seen[id]++);uint64_t g=a[i].gens[k];check(g>previous_max);for(int n=0;n<success;n++)check(gens[n]!=g);gens[success++]=g;if(g>maximum)maximum=g;}check(success==511);check(failed==129);for(int id=1;id<512;id++)check(seen[id]==1);check(me1_sema_create(0)==-1);hashval(success);hashval(failed);for(int i=0;i<CREATORS;i++)check(!pthread_create(&t[i],NULL,delete_many,&a[i]));pthread_barrier_wait(&barrier);for(int i=0;i<CREATORS;i++)check(!pthread_join(t[i],NULL));check(!pthread_barrier_destroy(&barrier));previous_max=maximum;}}
static void cross_id_progress(void){reset_trace();int aid=me1_sema_create_ex(0,10,1),bid=me1_sema_create_ex(0,10,0);check(aid!=bid);Arg a={.id=aid,.need=3,.slot=20,.infinite=1};pthread_t at;check(!pthread_create(&at,NULL,worker,&a));wait_pending(aid,1);bank_object_lock(aid);uint64_t gen=g_semas[aid].generation;bank_object_unlock(aid);for(int k=0;k<32;k++){Arg b;pthread_t bt;start(&bt,&b,bid,1,21);wait_pending(bid,1);check(!me1_sema_signal_n(bid,1));done(&b);join(bt,&b,0);check(!atomic_load(&a.done));bank_object_lock(aid);check(pending(aid)==1&&g_semas[aid].generation==gen&&g_semas[aid].count==0);bank_object_unlock(aid);reset_trace();}int n;check(!me1_sema_cancel(aid,0,&n));check(n==1);join(at,&a,SCE_SEMA_ECANCELED);check(!me1_sema_delete(aid));check(!me1_sema_delete(bid));}
static atomic_int churn_finished;
static atomic_ulong snapshot_count;
static void *churn(void *p){int slot=(int)(intptr_t)p;g_current_idx=slot;for(int k=0;k<300;k++){int id=me1_sema_create_ex(1,3,k&1);assert(id>0);assert(!me1_sema_poll(id,1));assert(!me1_sema_delete(id));}atomic_fetch_add(&churn_finished,1);return NULL;}
static void *diagnostic_reader(void *p){(void)p;uint64_t previous[512]={0};do{for(int id=1;id<512;id++){bank_object_lock(id);uint64_t g=g_semas[id].generation;assert(g>=previous[id]);previous[id]=g;if(g_semas[id].used){assert(g>0);assert(g_semas[id].count>=0&&g_semas[id].count<=g_semas[id].max);assert(g_semas[id].waiters==NULL);}bank_object_unlock(id);atomic_fetch_add(&snapshot_count,1);}}while(atomic_load(&churn_finished)<4);return NULL;}
static void diagnostic_churn(void){pthread_t t[4],reader;atomic_store(&churn_finished,0);atomic_store(&snapshot_count,0);check(!pthread_create(&reader,NULL,diagnostic_reader,NULL));for(int i=0;i<4;i++)check(!pthread_create(&t[i],NULL,churn,(void*)(intptr_t)i));for(int i=0;i<4;i++)check(!pthread_join(t[i],NULL));check(!pthread_join(reader,NULL));check(atomic_load(&snapshot_count)>=511);hashval(1200);}
static void broadcast_contract(void){for(int mode=0;mode<3;mode++){reset_trace();int id=me1_sema_create_ex(0,10,1);Arg a[4];pthread_t t[4];for(int i=0;i<4;i++){a[i]=(Arg){.id=id,.need=1,.slot=i,.infinite=1};check(!pthread_create(&t[i],NULL,worker,&a[i]));wait_pending(id,i+1);}int result;if(mode==0){check(!me1_sema_signal_n(id,4));result=0;}else if(mode==1){int n;check(!me1_sema_cancel(id,0,&n));check(n==4);result=SCE_SEMA_ECANCELED;}else{check(!me1_sema_delete(id));result=SCE_SEMA_EACCES;}for(int i=0;i<4;i++){done(&a[i]);join(t[i],&a[i],result);}if(mode!=2)check(!me1_sema_delete(id));}}
static void invalid_ids(void){int ids[]={-1,0,512,100000};for(int k=0;k<4;k++){int id=ids[k],n=-1;check(me1_sema_poll(id,1)==SCE_SEMA_ESRCH);check(me1_sema_signal_n(id,1)==SCE_SEMA_ESRCH);check(me1_sema_cancel(id,0,&n)==SCE_SEMA_ESRCH);check(me1_sema_delete(id)==-1);check(n==-1);}}
int main(int argc,char **argv){if(argc>1)return perf();for(int i=0;i<64;i++)g_threads[i].ps4_priority=700+(i%3);sequential();concurrent_capacity();cross_id_progress();diagnostic_churn();broadcast_contract();invalid_ids();mixed_progress();reuse();spurious_check();stress();capacity();clock_tests();isolated();uint64_t stable=digest;deadlines();printf("{\"isolated_target_wake_requests\":%llu,\"status\":\"PASS\",\"semantic_digest\":\"%016llx\",\"checks\":%llu,\"notifications\":%llu,\"synthetic_sleepers_notified\":%llu,\"native_wait_returns\":%llu}\n",(unsigned long long)isolated_target_wake_requests,(unsigned long long)stable,(unsigned long long)checks,(unsigned long long)notifications,(unsigned long long)synthetic_sleepers_notified,(unsigned long long)native_wait_returns);}
