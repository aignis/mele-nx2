#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <fcntl.h>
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
    const char *run=getenv("ME1_T1943_RUN_ROOT");
    const char *prefix="/data/local/tmp/me1-t1943-";
    if (!run || strncmp(run,prefix,strlen(prefix))) return -1;
    const char *suffix=run+strlen(prefix);
    if (!*suffix) return -1;
    for (const char *p=suffix;*p;p++)
        if (!((*p>='0' && *p<='9') || (*p>='a' && *p<='f') || *p=='-')) return -1;
    if (snprintf(save_root,sizeof save_root,"%s/savedata",run)>=(int)sizeof save_root) return -1;
    /* The runner seeds a fresh working copy, verified against the read-only originals.
     * Claim the parent exactly once. Never open the original console-save path. */
    char claim[512];struct stat st;
    if(snprintf(claim,sizeof claim,"%s/claimed",run)>=(int)sizeof claim) return -1;
    if(mkdir(claim,0700)) { perror("T1943 claim"); return -1; }
    if(lstat(save_root,&st) || !S_ISDIR(st.st_mode)) return -1;
    int sr=lift_savedata_set_root(save_root);
    int ar=lift_savedata_set_app_root(host_game_root(NULL));
    printf("T1943_ROOTS save=%s app=%s save_rc=%d app_rc=%d dialog=external_only\n",
           save_root,host_game_root(NULL),sr,ar);
    return sr || ar ? -1 : 0;
}

extern int lift_savedata_hle(const char *,const uint64_t *,uint8_t *,uint64_t,uint64_t *);
/* Enumerate the effective provider before the input script or guest executes.
 * This independent preflight creates no mount, file or dialog. */
int t1943_preflight_savedata(void) {
    uint8_t mem[8192]={0};uint64_t a[12]={0},ret=~0ull;
    int h=lift_savedata_hle("sceSaveDataInitialize3",a,mem,sizeof mem,&ret);
    printf("T1943_ENUM_INIT handled=%d ret=0x%llx\n",h,(unsigned long long)ret);
    if(!h || ret) return -1;
    uint32_t user=268435457,cap=8;uint64_t names=2048,filter=512;
    memcpy(mem+128,&user,4);memcpy(mem+144,&filter,8);
    strcpy((char*)mem+filter,"M1.John00%");
    memcpy(mem+256+8,&names,8);memcpy(mem+256+16,&cap,4);
    a[5]=128;a[4]=256;ret=~0ull;
    h=lift_savedata_hle("sceSaveDataDirNameSearch",a,mem,sizeof mem,&ret);
    uint32_t hits=0,count=0;memcpy(&hits,mem+256,4);memcpy(&count,mem+256+20,4);
    printf("T1943_ENUM_RESULT handled=%d ret=0x%llx hits=%u count=%u\n",h,(unsigned long long)ret,hits,count);
    int manual=0,automatic=0;
    if(h && !ret && count<=cap) for(uint32_t i=0;i<count;i++) {
        char dir[33];memcpy(dir,mem+names+32*i,32);dir[32]=0;
        printf("T1943_SAVE_ENUM %s\n",dir);
        manual|=!strcmp(dir,"M1.John00@01");automatic|=!strcmp(dir,"M1.John00@AutoSave");
    }
    int valid=h && !ret && count<=cap && manual && automatic;
    memset(a,0,sizeof a);ret=~0ull;
    h=lift_savedata_hle("sceSaveDataTerminate",a,mem,sizeof mem,&ret);
    printf("T1943_ENUM_GATE manual=%d autosave=%d terminate_handled=%d terminate_ret=0x%llx script=%s\n",manual,automatic,h,(unsigned long long)ret,valid&&h&&!ret?"permitted":"blocked");
    return valid && h && !ret ? 0 : -1;
}
