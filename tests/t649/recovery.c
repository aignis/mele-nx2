#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <assert.h>
static int step,fail_at,crash_at,crash_after,events,fail_secondary;
static char names[256][64];
static int before(const char *op) {
 ++step;snprintf(names[step],64,"%s",op);events=step;
 if(step==crash_at && !crash_after)_exit(99);
 if(step==fail_at || (fail_secondary && step>fail_at && ((fail_secondary==1 && !strcmp(op,"remove")) || !strcmp(op,"commit")))) {errno=EIO;return 1;}
 return 0;
}
static void after(void) {if(step==crash_at && crash_after)_exit(99);}
static FILE *io_open(const char *p,const char *m) {if(before(!strcmp(m,"w")?"open_write":"open_read"))return NULL;FILE*f=fopen(p,m);after();return f;}
static size_t io_read(void *p,size_t s,size_t n,FILE*f) {if(before("read"))return 0;size_t v=fread(p,s,n,f);after();return v;}
static size_t io_write(const void *p,size_t s,size_t n,FILE*f) {if(before("write"))return 0;size_t v=fwrite(p,s,n,f);after();return v;}
static int io_flush(FILE*f) {if(before("flush"))return -1;int v=fflush(f);after();return v;}
static int io_sync(int fd) {if(before("fsync"))return -1;int v=fsync(fd);after();return v;}
static int io_close(FILE*f) {int fail=before("close");int v=fclose(f);after();return fail?-1:v;}
static int io_remove(const char*p) {if(before("remove"))return -1;int v=remove(p);after();return v;}
static int io_rename(const char*a,const char*b) {
 if(before("rename_noreplace"))return -1;
 struct stat st;int v;
 if(!stat(b,&st)){errno=EEXIST;v=-1;}else v=rename(a,b);
 after();return v;
}
static void copy_disk(const char *src,const char *dst) {
 FILE *f=fopen(src,"rb");if(!f){assert(errno==ENOENT);unlink(dst);return;}
 FILE *g=fopen(dst,"wb");assert(g);char b[256];size_t n;
 while((n=fread(b,1,sizeof b,f)))assert(fwrite(b,1,n,g)==n);
 assert(!ferror(f));assert(!fclose(f));assert(!fclose(g));
}
static void disk(int restore) {
 const char *p[]={"cfg","cfg.bak","cfg.tmp"};
 for(unsigned i=0;i<3;i++){char b[64];snprintf(b,sizeof b,"disk-%s",p[i]);copy_disk(restore?b:p[i],restore?p[i]:b);}
}
static unsigned io_commit(void) {int fail=before("commit");if(!fail)disk(0);after();return fail?0x12345678:0;}
#define fopen io_open
#define fread io_read
#define fwrite io_write
#define fflush io_flush
#define fsync io_sync
#define fclose io_close
#define remove io_remove
#define rename io_rename
#define LIFT_CONFIG_COMMIT() io_commit()
#include "../../runtime/switch/source/lift_overlay.c"
#undef fopen
#undef fread
#undef fwrite
#undef fflush
#undef fsync
#undef fclose
#undef remove
#undef rename
static const LiftOverlayConfig old={1,0,60,1000,0},next={2,0,30,500,1};
static void put(const char*p,const LiftOverlayConfig*c) {char b[128];int n=lift_overlay_format(c,b,sizeof b);FILE*f=fopen(p,"w");assert(f);assert(fwrite(b,1,n,f)==(size_t)n);assert(!fclose(f));}
static void reset(int state) {
 fail_at=crash_at=step=events=fail_secondary=0;
 unlink("cfg");unlink("cfg.bak");unlink("cfg.tmp");
 if(state==0)put("cfg",&old);
 if(state==1)put("cfg.bak",&old);
 if(state==2){put("cfg",&old);put("cfg.bak",&next);}
 if(state==3){FILE*f=fopen("cfg","w");fputs("bad",f);fclose(f);put("cfg.bak",&old);}
 if(state==4){put("cfg",&old);FILE*f=fopen("cfg.bak","w");fputs("bad",f);fclose(f);}
 if(state==5){put("cfg.bak",&old);FILE*f=fopen("cfg.tmp","w");fputs("partial",f);fclose(f);}
 disk(0);
}
static void reboot(int had_old) {
 fail_at=crash_at=fail_secondary=0;step=0;
 LiftOverlayConfig c;
 int ok=lift_overlay_load(&c,"cfg");
 if(had_old)assert(ok);
 if(ok)assert(!memcmp(&c,&old,sizeof c)||!memcmp(&c,&next,sizeof c));
 for(int i=0;i<4;i++) {
  const LiftOverlayConfig *v=i%2?&old:&next;
  assert(lift_overlay_save(v,"cfg"));
  /* Fresh loader each time, as on a restart; .bak deliberately persists. */
  memset(&c,0,sizeof c);assert(lift_overlay_load(&c,"cfg"));assert(!memcmp(&c,v,sizeof c));
 }
}
int main(int argc,char**argv) {
 assert(argc==2);assert(!chdir(argv[1]));unsigned cases=0;
 for(int powerloss=0;powerloss<2;powerloss++) for(int state=0;state<7;state++) {
  reset(state);assert(lift_overlay_save(&next,"cfg"));int count=events;
  char ops[256][64];memcpy(ops,names,sizeof ops);reboot(state<6);cases++;
  for(int i=1;i<=count;i++) {
   reset(state);fail_at=i;int ok=lift_overlay_save(&next,"cfg");
   /* Failure is visible to the UI; the old config stays recoverable. */
   assert(!ok);if(powerloss){disk(1);}reboot(state<6);cases++;
   for(int after_op=0;after_op<2;after_op++) {
    reset(state);pid_t pid=fork();assert(pid>=0);
    if(!pid){crash_at=i;crash_after=after_op;lift_overlay_save(&next,"cfg");_exit(0);}
    int status;assert(waitpid(pid,&status,0)==pid);assert(WIFEXITED(status));
    assert(WEXITSTATUS(status)==99);if(powerloss){disk(1);}if(powerloss){disk(1);}reboot(state<6);cases++;
   }
   if(!strcmp(ops[i],"commit")) {
    for(int secondary=1;secondary<=2;secondary++) {
     reset(state);fail_at=i;fail_secondary=secondary;assert(!lift_overlay_save(&next,"cfg"));
     if(powerloss){disk(1);}reboot(state<6);cases++;
    }
   }
  }
 }
 /* A commit_new failure rolls back to the previously recovered value. */
 reset(1);assert(lift_overlay_save(&next,"cfg"));int commit=0;
 for(int i=1;i<=events;i++)if(!strcmp(names[i],"commit"))commit=i;
 reset(1);fail_at=commit;assert(!lift_overlay_save(&next,"cfg"));assert(errno==EIO);
 fail_at=step=0;LiftOverlayConfig c;assert(lift_overlay_load(&c,"cfg"));assert(!memcmp(&c,&old,sizeof c));
 reboot(1);cases++;
 printf("T649 recovery matrix PASS cases=%u (noreplace rename, failures, before/after interruption, rollback, repeated saves/reboots)\n",cases);
 return 0;
}
