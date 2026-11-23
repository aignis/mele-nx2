#include <pthread.h>
#include <assert.h>
#include <stdio.h>
static const pthread_attr_t *received;
static pthread_attr_t snapshot;
static int inits, destroys, creates, fail_set;
int pthread_attr_init(pthread_attr_t *p) { *p=(pthread_attr_t){0}; ++inits; return 0; }
int pthread_attr_destroy(pthread_attr_t *p) { (void)p; ++destroys; return 0; }
int pthread_attr_getstacksize(const pthread_attr_t *p, size_t *v) { *v=p->size; return 0; }
int pthread_attr_getstackaddr(const pthread_attr_t *p, void **v) { *v=p->address; return 0; }
int pthread_attr_setstacksize(pthread_attr_t *p, size_t v) { if(fail_set) return 22; p->size=v; return 0; }
int __real_pthread_create(pthread_t *t,const pthread_attr_t *a,void *(*fn)(void *),void *arg) { (void)t;(void)fn;(void)arg; received=a;snapshot=*a;++creates;return 17; }
int __wrap_pthread_create(pthread_t *,const pthread_attr_t *,void *(*)(void *),void *);
int main(void) {
 pthread_t t; pthread_attr_t a={0,0,42};
 assert(__wrap_pthread_create(&t,0,0,0)==17 && snapshot.size==0x400000 && !snapshot.address && inits==1 && destroys==1);
 assert(__wrap_pthread_create(&t,&a,0,0)==17 && received!=&a && snapshot.size==0x400000 && snapshot.flags==42 && a.size==0 && destroys==1);
 a.size=0x80000; assert(__wrap_pthread_create(&t,&a,0,0)==17 && received==&a && snapshot.size==0x80000);
 a.size=0; a.address=(void *)0x1000; assert(__wrap_pthread_create(&t,&a,0,0)==17 && received==&a && snapshot.address==a.address && snapshot.size==0);
 fail_set=1; assert(__wrap_pthread_create(&t,0,0,0)==22 && inits==2 && destroys==2 && creates==4);
 puts("VC_PTHREAD_STACK_PASS");
}
