#include <assert.h>
#include <pthread.h>
#include <errno.h>
#include <unistd.h>
static int inject_write, inject_sync;
static ssize_t bank_write(int fd,const void *p,size_t n){if(inject_write){errno=inject_write;inject_write=0;return -1;}return write(fd,p,n);}
static int bank_sync(int fd){if(inject_sync){errno=inject_sync;inject_sync=0;return -1;}return fsync(fd);}
#define write bank_write
#define fsync bank_sync
#include "lift_session.c"
#undef write
#undef fsync
void pf_switch_stop(void){}
void lift_capture_io_report(const char *s,int c){(void)s;(void)c;}
int lift_capture_exit_active(void){return 0;}
static int frame;
static int snapshot(char *p,size_t cap,void *ctx){(void)ctx;int n=snprintf(p,cap,"frames=%d cpu_main_ms=1000 cpu_cp_ms=500 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200",frame);frame+=100;return n;}
static pthread_barrier_t held,release_writer;
static void *holder(void *ctx){(void)ctx;lock(&profile_lock);pthread_barrier_wait(&held);pthread_barrier_wait(&release_writer);unlock(&profile_lock);return 0;}
int main(int argc,char **argv){assert(argc==2);int contend=strcmp(argv[1],"baseline")!=0;pthread_t worker;
assert(lift_session_start("session.partial","0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path("t8-telemetry.log"));lift_profile_register(snapshot,0);
FILE *m=fopen("overlay.log","w");assert(m);fputs("OVERLAY MARK tramo=1 ts=0\n",m);fclose(m);
#ifdef LIFT_SAMPLER_MARKED
if(!strcmp(argv[1],"marked"))lift_profile_mark(0);
#endif
if(contend){pthread_barrier_init(&held,0,2);pthread_barrier_init(&release_writer,0,2);assert(!pthread_create(&worker,0,holder,0));pthread_barrier_wait(&held);}
int recovery=!strcmp(argv[1],"recovery"), overflow=!strcmp(argv[1],"overflow");
unsigned total=overflow?32:22;
for(unsigned i=0;i<total;i++) {
    if(recovery && i==10) {
        pthread_barrier_wait(&release_writer);pthread_join(worker,0);
        assert(sampler_pending_count==10);
    }
    assert(lift_profile_sample(i*5000,!overflow && i==21));
}
if(overflow){assert(!lift_profile_sample(160000,0));assert(lift_telemetry_errno()==ENOBUFS);}
if(recovery)assert(!sampler_pending_count);
/* All calls returned while writer is STILL held, including final admission. */
if(contend && !recovery){assert(!!lift_profile_write_failed()==overflow);assert(sampler_pending_count==total);pthread_barrier_wait(&release_writer);pthread_join(worker,0);}
if(overflow){assert(lift_profile_sample(165000,1));}
if(!strcmp(argv[1],"ebusy"))inject_write=EBUSY;
if(!strcmp(argv[1],"eio"))inject_write=EIO;
if(!strcmp(argv[1],"fsync"))inject_sync=EIO;
lift_session_end();assert(!sampler_pending_count);
int expected=overflow || !strcmp(argv[1],"ebusy")||!strcmp(argv[1],"eio")||!strcmp(argv[1],"fsync");assert(!!lift_profile_write_failed()==expected);
printf("PASS pending=0 seq=%llu errno=%d failed=%d\n",(unsigned long long)telemetry_seq,lift_telemetry_errno(),lift_profile_write_failed());return 0;}
