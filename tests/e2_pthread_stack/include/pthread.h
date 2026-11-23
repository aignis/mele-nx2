#ifndef TEST_PTHREAD_H
#define TEST_PTHREAD_H
#include <stddef.h>
typedef unsigned long pthread_t;
typedef struct { void *address; size_t size; int flags; } pthread_attr_t;
int pthread_attr_init(pthread_attr_t *);
int pthread_attr_destroy(pthread_attr_t *);
int pthread_attr_getstacksize(const pthread_attr_t *, size_t *);
int pthread_attr_getstackaddr(const pthread_attr_t *, void **);
int pthread_attr_setstacksize(pthread_attr_t *, size_t);
#endif
