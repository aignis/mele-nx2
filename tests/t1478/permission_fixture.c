#define main t1472_existing_main
#include "../t1472/fixture.c"
#undef main
#include <sys/mman.h>
#include <sys/resource.h>
static pthread_barrier_t gate;
static void *context_revoke(void *arg){
 pthread_barrier_wait(&gate);assert(!mprotect(arg,4096,PROT_NONE));pthread_barrier_wait(&gate);return NULL;
}
int main(int argc,char **argv){
 struct rlimit lim={0,0};assert(!setrlimit(RLIMIT_CORE,&lim));assert(argc==3);
 int mode=atoi(argv[2]);guest=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(guest!=MAP_FAILED);
 uint64_t origin=0xabcdef0123456789ull;memcpy(guest+64,&origin,8);
 assert(lift_terminal_init(argv[1],"125-read-validation","t1478"));
 if(mode==1)assert(!mprotect(guest,4096,PROT_NONE));
 if(mode==2){
  /* A successful permission observation cannot pin a mapping for the copy. */
  assert(!mprotect(guest,4096,PROT_READ));
  assert(64<=LIFT_GUEST_SIZE && LIFT_GUEST_SIZE-64>=8);
  pthread_t th;assert(!pthread_barrier_init(&gate,NULL,2));assert(!pthread_create(&th,NULL,context_revoke,guest));
  pthread_barrier_wait(&gate);pthread_barrier_wait(&gate);pthread_join(th,NULL);
 }
 LiftHleCall call={0};call.result.value=UINT64_MAX;
 me1_dispatch_external_c(0x123456789abcdef0ull,mode==3?UINT64_MAX:64,&call);
 assert(call.result.value==0);munmap(guest,4096);return 0;
}
