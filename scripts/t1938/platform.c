#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
extern int lift_savedata_set_root(const char *);
extern int lift_savedata_set_app_root(const char *);
static char save_root[512];
const char *host_game_root(const char *fallback) {
    (void)fallback;
    return "/data/local/tmp/me1-bank/game/";
}
const char *t1931_savedata_root(void) { return save_root; }
int t1938_configure_roots(void) {
    const char *run=getenv("ME1_T1938_RUN_ROOT");
    const char *prefix="/data/local/tmp/me1-t1938-";
    if (!run || strncmp(run,prefix,strlen(prefix))) return -1;
    const char *suffix=run+strlen(prefix);
    if (!*suffix) return -1;
    for (const char *p=suffix;*p;p++)
        if (!((*p>='0' && *p<='9') || (*p>='a' && *p<='f') || *p=='-')) return -1;
    if (snprintf(save_root,sizeof save_root,"%s/savedata",run)>=(int)sizeof save_root) return -1;
    /* Fresh exclusive directory only: no reuse, seeding or access to real saves. */
    if (mkdir(save_root,0700)) { perror("T1938 mkdir savedata"); return -1; }
    int sr=lift_savedata_set_root(save_root);
    int ar=lift_savedata_set_app_root(host_game_root(NULL));
    printf("T1938_ROOTS save=%s app=%s save_rc=%d app_rc=%d dialog=external_only\n",
           save_root,host_game_root(NULL),sr,ar);
    return sr || ar ? -1 : 0;
}
