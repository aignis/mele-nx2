/* Switch-side platform layer for the real libc/libm/heapwatch HLE from runtime/bare.
 * Provides what bare gets from its linker script, boot code and trampoline.S. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "lift_diag.h"
#ifdef ME1_HOST_BENCH
#include <fcntl.h>
#include <dirent.h>
#include <strings.h>
#include <errno.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

/* Guest memory window. On bare this is a 3.5 GB .bss array; on the NRO it is a pointer
 * to an arena that the runtime must map before any hle_dispatch call (NOT done yet:
 * NULL until then, so any HLE touching guest memory faults visibly at a small address).
 * The bare sources are compiled from a copy with `extern uint8_t guest[]` rewritten to
 * `extern uint8_t *guest` (see Makefile.runtime-lift), so no source edit in runtime/bare. */
uint8_t *guest;

void me1_log(const char *s, uint64_t v) {
    if (lift_diag_enabled()) printf("%s0x%llx\n", s, (unsigned long long)v);
    else if (strstr(s, "FAIL") || strstr(s, "failed") || strstr(s, "UNIMPL_IMPORT"))
        fprintf(stderr, "%s0x%llx\n", s, (unsigned long long)v);
}
void me1_puts(const char *s) { LIFT_DIAG_PUTS(s); }
unsigned me1_trace_budget;
void me1_memcpy_note(uint64_t n) { (void)n; }   /* pd3_entry.c diagnostic hook */

/* HLE arguments and integer/FP results live in activation-local stack frames. */

/* Data blobs bare embeds with .incbin (OrbisTOC.bin, filelist.txt): empty for
 * Switch until its asset index is wired.  The host bench links filelist_blob.S,
 * generated from the real dump, so FIOS directory enumeration stays real. */
const uint8_t toc_blob_start[1] = {0};
extern const uint8_t toc_blob_end[] __attribute__((alias("toc_blob_start")));
#if !defined(ME1_HOST_BENCH) && !defined(ME1_NRO_FILELIST)
const char filelist_start[1] = {0};
extern const char filelist_end[] __attribute__((alias("filelist_start")));
#endif

/* Semihosting replacement for the GNM driver copy (bare uses `hlt #0xf000`). All operations
 * report failure, so live PM4 files are not written; the driver's counters/logs still run. */
int64_t sh(uint64_t op, void *blk) {
    static int once;
    if (!once) { once = 1; printf("LIFT_HLE_UNIMPL sh(semihosting) first op=0x%llx\n", (unsigned long long)op); }
    (void)blk;
    return -1;
}

/* Host-bench replacement for bare's AArch64 semihosting shim.  The copied
 * libc shim calls this only with host pointers; it implements FIOS' read-only
 * path without changing runtime/bare or fabricating file data. */
#ifdef ME1_HOST_BENCH
static int open_casefold(const char *path) {
 int fd=open(path,O_RDONLY); if(fd>=0 || errno!=ENOENT) return fd;
 if(!path || path[0]!='/') return -1;
 char resolved[4096]="", part[256]; const char *p=path+1; size_t n=0;
 while(*p){
  while(*p=='/')p++; if(!*p)break;
  size_t k=0; while(*p && *p!='/'){if(k+1>=sizeof part){errno=ENAMETOOLONG;return -1;}part[k++]=*p++;}part[k]=0;
  if(n+k+2>=sizeof resolved){errno=ENAMETOOLONG;return -1;}
  char exact[4096];snprintf(exact,sizeof exact,"%s/%s",resolved,part);struct stat st;
  if(stat(exact,&st)!=0){
   DIR *d=opendir(n?resolved:"/");if(!d)return -1;struct dirent *e;char match[256];int hits=0;
   while((e=readdir(d)))if(!strcasecmp(e->d_name,part)){if(strlen(e->d_name)>=sizeof match){closedir(d);errno=ENAMETOOLONG;return -1;}strcpy(match,e->d_name);hits++;}
   closedir(d);if(hits!=1){errno=hits?EEXIST:ENOENT;return -1;}strcpy(part,match);k=strlen(part);
  }
  resolved[n++]='/';memcpy(resolved+n,part,k+1);n+=k;
 }
 fd=open(resolved,O_RDONLY);
 if(fd>=0)printf("T1937_PATH_RESOLVED %s => %s\n",path,resolved);
 return fd;
}
int64_t host_sh_call(uint64_t op, uint64_t *block) {
    switch (op) {
    case 0x01: {
        const char *path = (const char *)(uintptr_t)block[0];
        int fd = open_casefold(path);
        if (fd < 0) {
            printf("HOST_FIOS_OPEN_MISS %s\n", path ? path : "(null)");
            fflush(stdout);
        }
        return fd;
    }
    case 0x02: return close((int)block[0]);
    case 0x06: {
        ssize_t got = read((int)block[0], (void *)(uintptr_t)block[1], (size_t)block[2]);
        return got < 0 ? -1 : (int64_t)(block[2] - (uint64_t)got);
    }
    case 0x0a: return lseek((int)block[0], (off_t)block[1], SEEK_SET) < 0 ? -1 : 0;
    case 0x0c: {
        struct stat st;
        return fstat((int)block[0], &st) ? -1 : (int64_t)st.st_size;
    }
    default: return -1;
    }
}
#endif
