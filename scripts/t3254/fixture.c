/* Exercise exact producer through existing profile API; static access only to hold lock. */
#include <assert.h>
#include <pthread.h>
#include <errno.h>
#include <unistd.h>
static int fail_write;
static ssize_t injected_write(int fd,const void *p,size_t n){if(fail_write){fail_write=0;errno=EBUSY;return -1;}return write(fd,p,n);}
#define write injected_write
#include "lift_session.c"
#undef write
/* Profiler lifecycle is outside this sampler bank. */
void pf_switch_stop(void){}
static int bad_callback;
static int snapshot(char *p,size_t cap,void *ctx){(void)ctx;if(bad_callback)return -1;return snprintf(p,cap,"valid_payload=1");}
static pthread_barrier_t held,release_lock;
static void *holder(void *ctx){(void)ctx;lock(&profile_lock);pthread_barrier_wait(&held);pthread_barrier_wait(&release_lock);unlock(&profile_lock);return 0;}
int main(int argc,char **argv){assert(argc==2);assert(lift_session_start("session.partial","0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path("telemetry.log"));lift_profile_register(snapshot,0);assert(lift_profile_sample(100,0));
if(!strcmp(argv[1],"lock")){pthread_t t;pthread_barrier_init(&held,0,2);pthread_barrier_init(&release_lock,0,2);assert(!pthread_create(&t,0,holder,0));pthread_barrier_wait(&held);assert(!lift_profile_sample(200,0));pthread_barrier_wait(&release_lock);pthread_join(t,0);}
else if(!strcmp(argv[1],"write")){fail_write=1;assert(!lift_profile_sample(200,0));}
else {bad_callback=1;assert(lift_profile_sample(200,0));bad_callback=0;}
assert(lift_profile_sample(300,0));assert(lift_profile_sample(400,0));printf("errno=%d write_failed=%d seq=%llu\n",lift_telemetry_errno(),lift_profile_write_failed(),(unsigned long long)telemetry_seq);lift_session_end();return 0;}
