#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
extern int t1938_configure_roots(void);
extern const char *t1931_savedata_root(void);
static int dirs,sets,apps,mkdir_rc,save_rc,app_rc;
int __wrap_mkdir(const char *p,mode_t mode) {
    assert(!strcmp(p,"/data/local/tmp/me1-t1938-abc123/savedata"));
    assert(mode==0700);dirs++;errno=EEXIST;return mkdir_rc;
}
int lift_savedata_set_root(const char *p) {
    assert(dirs==1);assert(!strcmp(p,t1931_savedata_root()));sets++;return save_rc;
}
int lift_savedata_set_app_root(const char *p) {
    assert(sets==1);assert(!strcmp(p,"/data/local/tmp/me1-bank/game/"));apps++;return app_rc;
}
static void reset(void) { dirs=sets=apps=mkdir_rc=save_rc=app_rc=0; }
int main(void) {
    const char *invalid[]={NULL,"/data/local/tmp/me1-t1931-savedata","relative","/data/local/tmp/me1-t1938-","/data/local/tmp/me1-t1938-../real","/data/local/tmp/me1-t1938-a/b"};
    for (unsigned i=0;i<sizeof invalid/sizeof *invalid;i++) {
        reset();if(invalid[i])setenv("ME1_T1938_RUN_ROOT",invalid[i],1);else unsetenv("ME1_T1938_RUN_ROOT");
        assert(t1938_configure_roots()!=0);assert(!dirs && !sets && !apps);
    }
    setenv("ME1_T1938_RUN_ROOT","/data/local/tmp/me1-t1938-abc123",1);
    reset();mkdir_rc=-1;assert(t1938_configure_roots()!=0);assert(dirs==1 && !sets && !apps);
    reset();save_rc=-1;assert(t1938_configure_roots()!=0);assert(dirs==1 && sets==1 && apps==1);
    reset();app_rc=-1;assert(t1938_configure_roots()!=0);assert(dirs==1 && sets==1 && apps==1);
    reset();assert(t1938_configure_roots()==0);assert(dirs==1 && sets==1 && apps==1);
    puts("T1938_ROOT_TEST_PASS invalid=6 existing=reject save_error=reject app_error=reject fresh=pass filesystem=wrapped");
}
