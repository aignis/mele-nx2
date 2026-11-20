/* Host-only observations for guest PCs 0x161ecbd and 0x747dda. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define LIMIT 0xe0000000ull
static unsigned long long entries, iter_count, dhread_count, dhread_cooked;
static int lookup_active;
extern uint8_t *guest;
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    extern void host_thread_probe_hle(const char *, uint64_t, const uint64_t *) __attribute__((weak));
    if (host_thread_probe_hle) host_thread_probe_hle(name,site,a);
    (void)site;
    if (strcmp(name, "sceFiosDHReadSync") || ret || a[3] >= LIMIT || LIMIT-a[3] < 0x19) return;
    dhread_count++;
    uint64_t p = a[3] + 0x18, n = LIMIT-p;
    if (n > 1024) n=1024;
    const char *path = (const char *)guest+p;
    if (!memchr(path, 0, (size_t)n)) return;
    if (strstr(path, "cookedorbis/") || strstr(path, "CookedOrbis/")) {
        dhread_cooked++;
        if (strstr(path, "Core.xxx")) {
            uint32_t flags; uint64_t size;
            memcpy(&size,guest+a[3],8); memcpy(&flags,guest+a[3]+8,4);
            printf("CORE_PROBE_DHREAD n=%llu cooked=%llu size=%llu flags=0x%x path=%s\n", dhread_count, dhread_cooked, (unsigned long long)size, flags, path);
            fflush(stdout);
        }
    }
}
static uint64_t read64(const uint8_t *g, uint64_t p) {
    uint64_t v=0; if (p < LIMIT && 8 <= LIMIT-p) memcpy(&v,g+p,8); return v;
}
void core_probe_entry(const uint8_t *guest, uint64_t rsi) {
    printf("CORE_PROBE_ENTRY n=%llu rsi=0x%" PRIx64 " name=\"", ++entries, rsi);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else {
        uint64_t max = LIMIT-rsi; if (max>1024) max=1024;
        uint64_t i=0;
        for (; i<max && guest[rsi+i]; i++) {
            unsigned c=guest[rsi+i];
            if (c>=32 && c<127 && c!='\\' && c!='"') putchar(c);
            else printf("\\x%02x", c);
        }
        if (i==max) printf("<TRUNCATED>");
    }
    printf("\"\n"); fflush(stdout);
}
void core_probe_iter(const uint8_t *g, uint64_t entry) {
    if (entry >= LIMIT || LIMIT-entry < 0x19) return;
    uint64_t p=entry+0x18, n=LIMIT-p; if (n>1024) n=1024;
    const char *path=(const char *)g+p;
    if (!memchr(path, 0, (size_t)n)) return;
    uint32_t flags; uint16_t name_off;
    memcpy(&flags,g+entry+8,4); memcpy(&name_off,g+entry+16,2);
    size_t len=strlen(path);
    printf("CORE_PROBE_ITER n=%llu flags=0x%x path=\"%s\" name_off=%u name=\"%s\"\n",
           ++iter_count,flags,path,name_off,name_off<=len ? path+name_off : "<OUT_OF_PATH>");
    uint64_t array=read64(g,0x2777e00); uint32_t count=0;
    memcpy(&count,g+0x2777e08,4);
    printf("CORE_PROBE_LIST n=%llu array=0x%llx count=%u\n",iter_count,(unsigned long long)array,count);
    fflush(stdout);
}
void core_probe_resolver(const uint8_t *guest, uint64_t rsi) {
    extern void host_thread_probe_dump(void) __attribute__((weak));
    static int once;
    if (once) return;
    static const uint16_t core[] = {'C','o','r','e',0};
    if (rsi >= LIMIT || sizeof core > LIMIT-rsi || memcmp(guest+rsi, core, sizeof core)) return;
    once = 1; lookup_active = 1;
    if (host_thread_probe_dump) host_thread_probe_dump();
    uint64_t obj=read64(guest,0x26b4058), vt=read64(guest,obj), fn=read64(guest,vt+0x10);
    printf("CORE_PROBE_RESOLVER obj=0x%" PRIx64 " vtable=0x%" PRIx64 " slot10=0x%" PRIx64 " rsi=0x%" PRIx64 " entries=%llu iter=%llu dhread=%llu cooked=%llu\n",obj,vt,fn,rsi,entries,iter_count,dhread_count,dhread_cooked);
    fflush(stdout);
}

extern int me1_current_slot(void);

/* Generic function-entry probe: fiber and caller guest PC (top of guest stack). */
void fn_entry_probe(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    uint64_t gret = read64(g, rsp);
    printf("FN_ENTRY site=0x%" PRIx64 " slot=%d rdi=0x%" PRIx64 " gret=0x%" PRIx64 "\n",
           site, me1_current_slot(), rdi, gret);
    fflush(stdout);
}

/* Constructor _fn_0x16b0c40: who constructs the package-list object and on which fiber.
 * gret = caller guest PC (top of guest stack at entry). */
void list_probe_ctor(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    uint64_t gret = read64(g, rsp);
    printf("LIST_CTOR site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " gret=0x%" PRIx64 "\n",
           site, me1_current_slot(), rdi, gret);
    fflush(stdout);
}

/* Queries _fn_0x16b3e70 / _fn_0x16b54e0: fiber, caller and looked-up wide string. */
void list_probe_query(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi, uint64_t rsi) {
    uint64_t gret = read64(g, rsp);
    printf("LIST_QUERY site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " gret=0x%" PRIx64 " rsi=0x%" PRIx64 " wide=\"",
           site, me1_current_slot(), rdi, gret, rsi);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else for (unsigned i = 0; i < 256 && rsi + 2ull*i + 2 <= LIMIT; i++) {
        uint16_t ch; memcpy(&ch, g + rsi + 2ull*i, 2);
        if (!ch) break;
        if (ch >= 32 && ch < 127) putchar((char)ch); else printf("\\u%04x", ch);
    }
    printf("\"\n"); fflush(stdout);
}

/* FIOS scanner virtual call at 0x161ecbd: real destination and fiber. */
void scanner_vcall_probe(const uint8_t *g, uint64_t rsi, uint64_t site, uint64_t rdi) {
    uint64_t vt = read64(g, rdi);
    uint64_t dest = read64(g, vt + 0x20);
    entries++;
    printf("SCANNER_VCALL n=%llu site=0x%" PRIx64 " slot=%d obj=0x%" PRIx64 " vtable=0x%" PRIx64 " dest=0x%" PRIx64 " name=\"",
           entries, site, me1_current_slot(), rdi, vt, dest);
    if (rsi >= LIMIT) printf("<OUT_OF_ARENA>");
    else {
        uint64_t max = LIMIT - rsi; if (max > 1024) max = 1024;
        uint64_t i = 0;
        for (; i < max && g[rsi + i]; i++) {
            unsigned c = g[rsi + i];
            if (c >= 32 && c < 127 && c != '\\' && c != '"') putchar(c);
            else printf("\\x%02x", c);
        }
        if (i == max) printf("<TRUNCATED>");
    }
    printf("\"\n"); fflush(stdout);
}

void core_probe_lookup(const uint8_t *g, uint64_t rsi, uint64_t site, uint64_t object) {
    if (!lookup_active) return;
    uint64_t vt=read64(g,object), fn=read64(g,vt+0xd8), array=read64(g,object+0x200);
    uint32_t count=0; if (object < LIMIT && LIMIT-object >= 0x20c) memcpy(&count,g+object+0x208,4);
    printf("CORE_PROBE_LOOKUP site=0x%" PRIx64 " rdi=0x%" PRIx64 " vtable=0x%" PRIx64 " slotd8=0x%" PRIx64 " array=0x%" PRIx64 " count=%u rsi=0x%" PRIx64 " wide=\"", site, object, vt, fn, array, count, rsi);
    if (rsi>=LIMIT) printf("<OUT_OF_ARENA>");
    else {
        for (unsigned i=0; i<512 && rsi+2ull*i+2<=LIMIT; i++) {
            uint16_t ch; memcpy(&ch,g+rsi+2ull*i,2); if (!ch) break;
            if (ch>=32 && ch<127 && ch!='\\' && ch!='"') putchar(ch);
            else printf("\\u%04x", ch);
        }
    }
    printf("\"\n"); fflush(stdout);
}
