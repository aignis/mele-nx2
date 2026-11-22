#pragma once
#include <sys/types.h>
struct _reent;
typedef struct { ssize_t (*write_r)(struct _reent *, void *, const char *, size_t); } devoptab_t;
extern const devoptab_t *devoptab_list[];
enum { STD_OUT = 1, STD_ERR = 2 };
