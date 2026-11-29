#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int64_t host_sh_call(uint64_t, uint64_t *);
static int64_t sh_call(uint64_t op, uint64_t *b) { return host_sh_call(op,b); }
#define ME1_HOST_ROOT "/compiled-default/"
#include "resolver.h"
static void opened(const char *p) {
    int64_t fd=sh_open(p); assert(fd>=0); assert(sh_flen(fd)==7);
    uint8_t b[8]={0}; assert(sh_read(fd,b,7)==7); assert(!memcmp(b,"fixture",7));
    assert(sh_seek(fd,0)==0); sh_close(fd);
}
int main(int argc,char **argv) {
    assert(argc==2); setenv("ME1_GAME_ROOT",argv[1],1);
    const char *p="/app0/BIOGame/CookedOrbis/Coalesced_INT.bin";
    assert(fl_file_size(p)==7);
#ifdef CONTROL
    assert(sh_open(p)<0);
    opened("/app0/BioGame/CookedOrbis/Coalesced_INT.bin");
    puts("PASS control: indexed size succeeds, case-mismatched open fails");
#else
    opened(p);
    opened("/app0/biogame\\cookedorbis\\coalesced_int.BIN");
    opened("/app0/BIOGame/./Cache/../CookedOrbis/Coalesced_INT.bin");
    opened("/app0/Other/FILE.bin");
    /* Absent optional files and near-prefix names must remain failures. */
    assert(sh_open("/app0/Binaries/EpicInternal.txt")<0);
    assert(sh_open("/app0/BIOGame/CookedOrbis/Coalesced_INT.bin.extra")<0);
    assert(sh_open("/app0/BIOGame/CookedOrbis/Coalesced_IN.bin")<0);
    /* A stale indexed entry must not fabricate a successful open. */
    assert(fl_file_size("/app0/BIOGame/Absent.bin")==7);
    assert(sh_open("/app0/BIOGame/Absent.bin")<0);
    /* Unknown non-indexed files preserve the previous fallback. */
    opened("/app0/unindexed.bin");
    /* Wrong runtime root stays a real failure. */
    setenv("ME1_GAME_ROOT","/nonexistent-t945",1);assert(sh_open(p)<0);
    unsetenv("ME1_GAME_ROOT");char buf[1024];
    assert(!strcmp(sh_hostpath("/app0/a.bin",buf,sizeof buf),"/compiled-default/a.bin"));
    setenv("ME1_GAME_ROOT","",1);
    assert(!strcmp(sh_hostpath("/app0/a.bin",buf,sizeof buf),"/compiled-default/a.bin"));
    puts("PASS candidate: canonical open/read/size/seek, normalization, generic index, fallback and negatives");
#endif
}
