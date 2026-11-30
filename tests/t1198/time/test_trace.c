#include "trace.c"
#include <assert.h>
unsigned char *guest;
int me1_current_slot(void){return -1;}
uint64_t base_hle(const char*n,const uint64_t*a,void*r){return 77;}
int base_lock(pthread_mutex_t*m){return 0;}int base_unlock(pthread_mutex_t*m){return 0;}
uint64_t base_diag(uint64_t pc){return pc;}void base_flip(uint64_t f){}
int __real_main(int n,char**v){return 0;}
int base_gnm(const char*n,const uint64_t*a,uint64_t*r){return 0;}
int main(void){guest=calloc(4096,1);enabled=1;record(8,0,0,0,0);
 errno=EDOM;record(1,256,0,4096,1);assert(errno==EDOM);record(2,256,0,4096,0);
 record(6,0,0,0,0);struct timespec ts={0,1000000};nanosleep(&ts,0);record(7,0,0,0,0);
 record(1,512,0,4000,1);record(2,512,1,4000,0);record(3,512,1,4000,1);
 record(2,256,1,4096,0);record(3,256,1,4096,1);record(9,0,30,0,0);
 assert(!active&&!depth);assert(!header[6]&&!header[8]&&!header[9]&&!header[10]&&!header[11]&&!header[12]);
 unsigned starts=0,ready=0,returns=0;for(unsigned i=0;i<header[5];i++){assert(events[i].commit==i+1);if(events[i].kind==1)starts++;if(events[i].kind==3)ready++;if(events[i].kind==2){returns++;assert(events[i].f[1]==1);}}
 assert(starts==2&&ready==2&&returns==2);assert(totals_w[3]>=1000000);assert(totals_c[4]>0);puts("TRACE MODEL PASS nested episodes, all returns, exclusive clocks, suspension, zero losses");return 0;}
