#include <sys/types.h>
#include <stddef.h>
struct _reent;
typedef struct { ssize_t (*write_r)(struct _reent *,void *,const char *,size_t); } devoptab_t;
extern const devoptab_t *devoptab_list[];
#define STD_OUT 1
#define STD_ERR 2
