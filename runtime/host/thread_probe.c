#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern int me1_current_slot(void);
extern uint64_t me1_threads_current_guest_fn(void);
extern uint8_t *guest;
static uint64_t blocks[49], last[49], fn[49];
static struct { uint64_t rip, count; } targets[1024];
static struct { const char *name; uint64_t site, count; } hles[512];
void host_thread_probe_block(uint64_t rip) {
    int slot=me1_current_slot(); unsigned i=(slot<0 || slot>=48)?48u:(unsigned)slot;
    blocks[i]++; last[i]=rip; fn[i]=me1_threads_current_guest_fn();
    if (slot == 15) for (unsigned k=0;k<1024;k++) {
        if (targets[k].rip==rip || !targets[k].count) { targets[k].rip=rip; targets[k].count++; break; }
    }
    if (slot == 15 && rip == 0x16b54e0) {
        register uint64_t rsi __asm__("x23");
        char wide[257]; unsigned j=0;
        if (rsi < 0xe0000000ull - 512) for (;j<256;j++) { uint16_t ch; memcpy(&ch,guest+rsi+j*2,2); if (!ch) break; wide[j]=(ch>=32 && ch<127)?(char)ch:'?'; }
        wide[j]=0;
        printf("THREAD15_LOOKUP rip=0x%llx rsi=0x%llx wide=\"%s\"\n",(unsigned long long)rip,(unsigned long long)rsi,wide);
    }
}
void host_thread_probe_hle(const char *name, uint64_t site, const uint64_t *a) {
    if (me1_current_slot()!=15) return;
    for (unsigned k=0;k<512;k++) if (!hles[k].count || (hles[k].site==site && !strcmp(hles[k].name,name))) {
        hles[k].name=name; hles[k].site=site; hles[k].count++; break;
    }
    if (strstr(name,"Fios")) printf("THREAD15_FIOS name=%s site=0x%llx args=%llx,%llx,%llx,%llx\n",name,(unsigned long long)site,(unsigned long long)a[5],(unsigned long long)a[4],(unsigned long long)a[3],(unsigned long long)a[2]);
}
void host_thread_probe_dump(void) {
    for (unsigned i=0;i<49;i++) if(blocks[i])
        printf("THREAD_BLOCKS slot=%d fn=0x%llx indirect_blocks=%llu last=0x%llx\n",i==48?-1:(int)i,(unsigned long long)fn[i],(unsigned long long)blocks[i],(unsigned long long)last[i]);
    for (unsigned k=0;k<1024 && targets[k].count;k++) printf("THREAD15_TARGET rip=0x%llx count=%llu\n",(unsigned long long)targets[k].rip,(unsigned long long)targets[k].count);
    for (unsigned k=0;k<512 && hles[k].count;k++) printf("THREAD15_HLE name=%s site=0x%llx count=%llu\n",hles[k].name,(unsigned long long)hles[k].site,(unsigned long long)hles[k].count);
    fflush(stdout);
}
