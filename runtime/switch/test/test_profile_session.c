/* Host regression for session profile persistence. */
#include "lift_session.h"
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <fcntl.h>
static int calls;
static int snapshot(char *p, size_t cap, void *ctx) {
    (void)ctx; __atomic_add_fetch(&calls, 1, __ATOMIC_RELAXED);
    return snprintf(p, cap, "profile\rforged\nline");
}
static int oversized(char *p, size_t cap, void *ctx) { (void)p; (void)cap; (void)ctx; return 99999; }
static void *finish(void *p) { (void)p; lift_profile_sample(9, 1); return 0; }
static void *close_session(void *p) { (void)p; lift_session_end(); return 0; }
int main(int argc, char **argv) {
    char mainpath[]="/tmp/me1-main-XXXXXX", extra[]="/tmp/me1-extra-XXXXXX";
    int f=mkstemp(mainpath), g=mkstemp(extra); assert(f>=0 && g>=0); close(f); close(g);
    assert(lift_session_start(mainpath,"0123456789abcdef0123456789abcdef",1,2));
    if (argc > 1 && (!strcmp(argv[1], "no-attach") || !strcmp(argv[1], "attach-failure"))) {
        if (!strcmp(argv[1], "attach-failure")) {
            assert(!unlink(extra)); assert(!mkdir(extra, 0700));
            assert(!lift_session_attach_path(extra));
        }
        assert(!lift_profile_write_failed());
        lift_profile_register(snapshot, 0);
        assert(!lift_profile_sample(42, 0));
        assert(lift_profile_write_failed());
        assert(!lift_session_append_profile("x", 1, 1));
        assert(lift_profile_write_failed());
        lift_session_end();
        if (!strcmp(argv[1], "attach-failure")) assert(!rmdir(extra));
        else assert(!unlink(extra));
        assert(!unlink(mainpath)); puts("PROFILE_MISSING_DESTINATION_PASS"); return 0;
    }
    assert(lift_session_attach_path(extra));
    if (argc > 1 && !strcmp(argv[1], "fault")) {
        int bad = open("/dev/full", O_WRONLY); assert(bad >= 0);
        struct stat target, candidate; assert(!stat(extra, &target));
        int fd = -1; for (int i = 3; i < 1024; ++i) if (i != bad && !fstat(i, &candidate) && candidate.st_dev == target.st_dev && candidate.st_ino == target.st_ino) { fd = i; break; }
        assert(fd >= 0 && dup2(bad, fd) == fd); close(bad);
        assert(!lift_session_append_profile("x", 1, 0)); assert(lift_profile_write_failed());
        lift_session_end(); unlink(extra); unlink(mainpath); puts("PROFILE_WRITE_FAILURE_PASS"); return 0;
    }
    if (argc > 1 && !strcmp(argv[1], "trunc")) {
        lift_profile_register(oversized, 0); assert(!lift_profile_sample(1, 0));
        FILE *f=fopen(extra,"r"); char buf[512]={0}; assert(f); assert(fread(buf,1,sizeof(buf)-1,f)>0); fclose(f);
        assert(strstr(buf,"PROFILE_TRUNCATED")); lift_session_end(); unlink(mainpath); unlink(extra);
        puts("PROFILE_FORMAT_TRUNCATION_PASS"); return 0;
    }
    lift_profile_register(snapshot, 0);
    assert(lift_profile_sample(123,0));
    char *chunk=malloc(1024); assert(chunk); memset(chunk,'a',1024);
    for (int i=0;i<239;i++) assert(lift_session_append_profile(chunk,1024,0));
    assert(!lift_session_append_profile(chunk,2048,0));
    for (int i=0;i<15;i++) assert(lift_session_append_profile(chunk,1024,1));
    assert(!lift_session_append_profile(chunk,2048,1));
    for (int i=0;i<960;i++) assert(lift_session_append_audio(chunk,1024,0));
    assert(!lift_session_append_audio(chunk,1,0));
    for (int i=0;i<64;i++) assert(lift_session_append_audio(chunk,1024,1));
    assert(!lift_session_append_audio(chunk,1,1));
    FILE *out=fopen(extra,"a"); assert(out); fputs("BRIDGE_STOP\n",out); fclose(out);
    pthread_t threads[8]; for(int i=0;i<8;i++) assert(!pthread_create(&threads[i],0,finish,0));
    for(int i=0;i<8;i++) pthread_join(threads[i],0);
    for(int i=0;i<8;i++) assert(!pthread_create(&threads[i],0,close_session,0));
    for(int i=0;i<8;i++) pthread_join(threads[i],0);
    assert(calls==2); assert(!lift_profile_write_failed());
    out=fopen(extra,"r"); assert(out); fseek(out,0,SEEK_END); long n=ftell(out); rewind(out);
    char *text=calloc(1,(size_t)n+1); assert(text && fread(text,1,(size_t)n,out)==(size_t)n); fclose(out);
    assert(strstr(text,"tick=123 SAMPLER seq="));
    assert(strstr(text,"profile forged line \n"));
    assert(strstr(text,"PROFILE_TRUNCATED\n"));
    char *stop=strstr(text,"BRIDGE_STOP\n"), *last=strstr(text,"tick=9 SAMPLER seq="), *end=strstr(text,"RUN_END");
    assert(stop && last && end && stop<last && last<end); assert(!strstr(end+1,"RUN_END"));
    unlink(mainpath); unlink(extra); free(text); free(chunk); puts("PROFILE_SESSION_PASS"); return 0;
}
