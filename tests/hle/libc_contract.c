#include <stdint.h>
#include <stdio.h>
#include <string.h>
uint8_t guest[96u * 1024u * 1024u];
void me1_memcpy_note(uint64_t n) { (void)n; }   /* pd3_entry.c hook, referenced by libc_shims.c */
extern uint64_t hle_dispatch(const char *, const uint64_t *);
static uint64_t call(const char *name, uint64_t di, uint64_t si, uint64_t dx) {
    uint64_t a[8] = {0}; a[5]=di; a[4]=si; a[3]=dx;
    return hle_dispatch(name,a);
}
int main(int argc,char **argv) {
    int ok=0;
    if(argc!=2) return 2;
    memset(guest+0x100,0xcc,64);
    memcpy(guest+0x200,"abc",4);
    if(!strcmp(argv[1],"strlen")) ok=call("strlen",0x200,0,0)==3;
    else if(!strcmp(argv[1],"memcpy"))
        ok=call("memcpy",0x100,0x200,4)==0x100 && !memcmp(guest+0x100,"abc",4);
    else if(!strcmp(argv[1],"strncpy-padding"))
        ok=call("strncpy",0x100,0x200,6)==0x100 && !memcmp(guest+0x100,"abc\0\0\0",6) && guest[0x106]==0xcc;
    else if(!strcmp(argv[1],"strcpy-terminator"))
        ok=call("strcpy",0x100,0x200,0)==0x100 && !memcmp(guest+0x100,"abc",4) && guest[0x104]==0xcc;
    else if(!strcmp(argv[1],"strcpy-unused-rdx"))
        ok=call("strcpy",0x100,0x200,UINT64_MAX)==0x100 && !memcmp(guest+0x100,"abc",4);
    else if(!strcmp(argv[1],"memmove-overlap-right")) {
        memcpy(guest+0x100,"abcdef",7);
        ok=call("memmove",0x101,0x100,5)==0x101 && !memcmp(guest+0x100,"aabcde",7);
    } else if(!strcmp(argv[1],"memmove-overlap-left")) {
        memcpy(guest+0x100,"abcdef",7);
        ok=call("memmove",0x100,0x101,5)==0x100 && !memcmp(guest+0x100,"bcdeff",7);
    } else if(!strcmp(argv[1],"malloc-small")) {
        uint64_t p=call("malloc",32,0,0),q=call("malloc",32,0,0);
        ok=p && q>=p+32 && p%16==0 && q+32<=sizeof guest;
    } else if(!strcmp(argv[1],"calloc-small")) {
        uint64_t p=call("calloc",3,8,0);
        unsigned char zeros[24]={0};
        ok=p && p<=sizeof guest-24 && !memcmp(guest+p,zeros,24);
    } else if(!strcmp(argv[1],"malloc-overflow")) ok=call("malloc",UINT64_MAX,0,0)==0;
    else if(!strcmp(argv[1],"calloc-overflow")) ok=call("calloc",UINT64_C(1)<<63,2,0)==0;
    else if(!strcmp(argv[1],"audit-errno")) {
        uint64_t e=call("__error",0,0,0);
        ok=e && e+4<=sizeof guest && call("__error",0,0,0)==e;
    } else if(!strcmp(argv[1],"audit-stdio")) {
        ok=call("fopen",0x200,0x200,0)==0 && call("fwrite",0x200,1,7)==7 && call("fread",0x200,1,7)==0 &&
           call("fseek",0,0,0)==UINT64_MAX && call("feof",0,0,0)==1;
    } else if(!strcmp(argv[1],"audit-unimpl-enosys")) {
        ok=call("sceHttpInit",0,0,0)==0x8002004Eull && call("sceKernelIsProspero",0,0,0)==0 &&
           call("scePthreadAttrInit",0,0,0)==0 && call("totally_unknown_symbol",5,0,0)==0;
    } else if(!strcmp(argv[1],"audit-msgdialog")) {
        call("sceMsgDialogInitialize",0,0,0); call("sceMsgDialogOpen",0x300,0,0);
        ok=call("sceMsgDialogUpdateStatus",0,0,0)==3 && call("sceMsgDialogGetStatus",0,0,0)==3 &&
           call("sceMsgDialogGetResult",0x400,0,0)==0 && *(int32_t*)(guest+0x404)==0 && *(int32_t*)(guest+0x408)==1;
    } else if(!strcmp(argv[1],"audit-savedata-create")) {
        uint64_t ro=call("sceSaveDataMount2",0x500,0x600,0);   /* mode 0 first: must fail */
        ok=ro!=0;
        *(uint32_t*)(guest+0x500+32)=4;
        ok=ok && call("sceSaveDataMount2",0x500,0x600,0)==0 && !strcmp((char*)guest+0x600,"/savedata0");
    } else if(!strcmp(argv[1],"audit-getstack")) {
        ok=call("scePthreadAttrGetstack",0,0x700,0x710)==0 && *(uint64_t*)(guest+0x710)==0x100000;
    } else return 2;
    printf("%s: %s\n",argv[1],ok?"PASS":"FAIL");
    return ok?0:1;
}
