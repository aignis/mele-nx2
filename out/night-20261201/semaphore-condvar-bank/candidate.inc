#define SEMA_MAX 512
#define SEMA_PENDING 1
#define SCE_SEMA_OK 0
#define SCE_SEMA_ESRCH ((int)0x80020003)
#define SCE_SEMA_EACCES ((int)0x8002000d)
#define SCE_SEMA_EBUSY ((int)0x80020010)
#define SCE_SEMA_EINVAL ((int)0x80020016)
#define SCE_SEMA_ETIMEDOUT ((int)0x8002003c)
#define SCE_SEMA_ECANCELED ((int)0x80020055)
typedef struct SemaWaiter { struct SemaWaiter *next; int need, priority, result;
#ifdef LIFT_WG_ENABLED
 int diag_slot; uint64_t diag_deadline;
#endif
} SemaWaiter;
static struct { int count, used, max, init, fifo; uint64_t generation; SemaWaiter *waiters; } g_semas[SEMA_MAX];
static uint64_t sema_epoch;
static int main_ps4_priority = 700;
static int sema_valid(int id) { return id>0 && id<SEMA_MAX && g_semas[id].used; }
static void sema_wake_all(int id) { if(bank_ready[id])lift_cond_broadcast(&bank_conditions[id]); }
/* Snapshot at entry, before sema_lock: setters own thread_lock. Never nest
 * the thread/service locks or re-sort an already queued waiter on Setprio. */
static int sema_snapshot_priority(void) {
 lift_mutex_lock(&thread_lock);
 int s=me1_current_slot();
 int priority=s>=0 && s<THREAD_MAX ? g_threads[s].ps4_priority : main_ps4_priority;
 lift_mutex_unlock(&thread_lock);
 return priority;
}
/* AddWaiter: FIFO appends; priority inserts before the first lower-priority (greater number) waiter. */
static void sema_add_waiter(int id,SemaWaiter *w) {
 SemaWaiter **p=&g_semas[id].waiters;
 if(g_semas[id].fifo)while(*p)p=&(*p)->next;
 else while(*p && (*p)->priority<=w->priority)p=&(*p)->next;
 w->next=*p;*p=w;
}
static void sema_remove_waiter(int id,SemaWaiter *w) {
 for(SemaWaiter **p=&g_semas[id].waiters;*p;p=&(*p)->next)if(*p==w){*p=w->next;return;}
}
/* Resolve every waiter of a slot with `result` (Cancel/Delete). Returns how many there were. */
static int sema_release_all(int id,int result) {
 int n=0;for(SemaWaiter *w=g_semas[id].waiters,*next;w;w=next){next=w->next;w->next=NULL;w->result=result;n++;}
 g_semas[id].waiters=NULL;if(n)sema_wake_all(id);return n;
}
int me1_sema_create_ex(int initial,int max,int fifo) {
 lift_mutex_lock(&sema_lock);for(int i=1;i<SEMA_MAX;i++)if(!g_semas[i].used) {
  g_semas[i].used=1;g_semas[i].count=initial;g_semas[i].init=initial;g_semas[i].max=max;g_semas[i].fifo=fifo;
  g_semas[i].waiters=NULL;g_semas[i].generation=++sema_epoch;
  thread_event("sema_create",me1_current_slot(),i);lift_mutex_unlock(&sema_lock);return i;
 }
 lift_mutex_unlock(&sema_lock);return -1;
}
/* Legacy runtime entry: unbounded maximum, FIFO grant order. */
int me1_sema_create(int initial) { return me1_sema_create_ex(initial,0x7fffffff,1); }
int me1_sema_signal_n(int id,int n) {
 lift_mutex_lock(&sema_lock);if(!sema_valid(id)){lift_mutex_unlock(&sema_lock);return SCE_SEMA_ESRCH;}
 if((int64_t)g_semas[id].count+n>(int64_t)g_semas[id].max){lift_mutex_unlock(&sema_lock);return SCE_SEMA_EINVAL;}
 g_semas[id].count+=n;int granted=0;
 for(SemaWaiter **p=&g_semas[id].waiters;*p;) {
  SemaWaiter *w=*p;if(w->need>g_semas[id].count){p=&w->next;continue;}
  *p=w->next;w->next=NULL;g_semas[id].count-=w->need;w->result=SCE_SEMA_OK;bank_grant(w);granted++;
 }
 if(granted)sema_wake_all(id);
 thread_event("sema_signal",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);return SCE_SEMA_OK;
}
int me1_sema_signal(int id) { return me1_sema_signal_n(id,1)==SCE_SEMA_OK?0:-1; }
int me1_sema_cancel(int id,int set_count,int *num_waiters) {
 lift_mutex_lock(&sema_lock);if(!sema_valid(id)){lift_mutex_unlock(&sema_lock);return SCE_SEMA_ESRCH;}
 int n=sema_release_all(id,SCE_SEMA_ECANCELED);if(num_waiters)*num_waiters=n;
 g_semas[id].count=set_count<0?g_semas[id].init:set_count;
 lift_mutex_unlock(&sema_lock);return SCE_SEMA_OK;
}
/* sceKernelDeleteSema used to be an unhandled stub: handles were never recycled, the table filled up,
 * sceKernelCreateSema failed and the guest spun on sceKernelWaitSema(-1) (long2: slot 29 starved).
 * Delete now also resolves parked waiters with EACCES, as OrbisSem::Delete. */
int me1_sema_delete(int id) {
 lift_mutex_lock(&sema_lock);if(!sema_valid(id)){lift_mutex_unlock(&sema_lock);return -1;}
 sema_release_all(id,SCE_SEMA_EACCES);g_semas[id].used=0;g_semas[id].count=0;g_semas[id].generation=++sema_epoch;
 sema_wake_all(id);lift_mutex_unlock(&sema_lock);return 0;
}
/* Core wait. ns: native relative timeout (UINT64_MAX infinite, 0 immediate). coop_tries: cooperative yield
 * bound. *elapsed_ns (optional) receives the native wait time for the timeout write-back. */
static int sema_wait_core(int id,int need,int can_block,uint64_t ns,int coop_tries,uint64_t *elapsed_ns) {
 lift_sync_assert_unlocked();
 int priority=sema_snapshot_priority();
 uint64_t start=wait_now_ns(),until=wait_deadline(ns);
 if(elapsed_ns)*elapsed_ns=0;
 lift_mutex_lock(&sema_lock);
 if(!sema_valid(id)){lift_mutex_unlock(&sema_lock);return SCE_SEMA_ESRCH;}
 if(g_semas[id].count>=need){g_semas[id].count-=need;thread_event("sema_wait_ok",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);return SCE_SEMA_OK;}
 if(!can_block){lift_mutex_unlock(&sema_lock);return SCE_SEMA_EBUSY;}
 if(lift_preemptive_mode && ns==0){lift_mutex_unlock(&sema_lock);return SCE_SEMA_ETIMEDOUT;}
 SemaWaiter w={NULL,need,g_semas[id].fifo?0:priority,SEMA_PENDING};
#ifdef LIFT_WG_ENABLED
 w.diag_slot=me1_current_slot();w.diag_deadline=until;
#endif
 sema_add_waiter(id,&w); bank_enqueue(&w,id);
 if(lift_preemptive_mode) {
  LiftCond *cond=lift_cond_ensure(&bank_conditions[id],&bank_ready[id]);
  while(w.result==SEMA_PENDING) {
   uint64_t left=wait_left(until);if(!left)break;
   uint64_t audio_wait_start=g_current_idx==18?wait_now_ns():0;
   int rc=lift_cond_wait_ns(cond,&sema_lock,left);
   if(audio_wait_start)audio_observed_wait_ns+=wait_now_ns()-audio_wait_start;
   if(rc && rc!=ETIMEDOUT)break;
  }
 } else {
  for(int k=0;k<coop_tries && w.result==SEMA_PENDING;k++) {
   thread_event("sema_wait_yield",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);me1_yield();lift_mutex_lock(&sema_lock);
  }
 }
 /* Still pending means still linked in this slot's list: Cancel/Delete would have resolved it. */
 if(w.result==SEMA_PENDING){sema_remove_waiter(id,&w);w.result=SCE_SEMA_ETIMEDOUT;thread_event("sema_wait_timeout",me1_current_slot(),id);}
 if(elapsed_ns)*elapsed_ns=wait_now_ns()-start;
 lift_mutex_unlock(&sema_lock);return w.result;
}
/* sceKernelWaitSema: timeout_us NULL = infinite; remaining time written back like OrbisSem::WaitingThread::Wait. */
int me1_sema_wait_full(int id,int need,uint32_t *timeout_us,int coop_tries) {
 if(!lift_preemptive_mode)return sema_wait_core(id,need,1,UINT64_MAX,coop_tries,NULL);
 if(timeout_us && *timeout_us==0) {
  int rc=sema_wait_core(id,need,0,0,0,NULL);return rc==SCE_SEMA_EBUSY?SCE_SEMA_ETIMEDOUT:rc;
 }
 uint64_t elapsed=0;
 int rc=sema_wait_core(id,need,1,timeout_us?(uint64_t)*timeout_us*1000ull:UINT64_MAX,0,&elapsed);
 if(timeout_us) {
  uint64_t us=elapsed/1000ull;
  *timeout_us=rc==SCE_SEMA_OK ? (us>=*timeout_us?0:*timeout_us-(uint32_t)us) : 0;
 }
 return rc;
}
int me1_sema_poll(int id,int need) { return sema_wait_core(id,need,0,0,0,NULL); }
int me1_sema_wait(int id,int tries) {
 if(lift_preemptive_mode)return me1_sema_wait_ns(id,tries>0?(uint64_t)tries*1000000ull:0);
 /* Legacy runtime API: deletion (ESRCH/EACCES) keeps its old -1; HLE callers use me1_sema_wait_full. */
 int rc=sema_wait_core(id,1,1,UINT64_MAX,tries,NULL);return rc==SCE_SEMA_ESRCH||rc==SCE_SEMA_EACCES?-1:rc;
}
int me1_sema_wait_ns(int id,uint64_t ns) {
 int rc=sema_wait_core(id,1,1,ns,0,NULL);return rc==SCE_SEMA_ESRCH||rc==SCE_SEMA_EACCES?-1:rc;
}

