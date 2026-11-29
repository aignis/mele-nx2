// Standalone, single-threaded replay. No production runtime or live guest memory.
#include "probe.h"
#include "fixtures.hpp"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <unistd.h>
#include <time.h>
#ifdef __SWITCH__
#include <switch.h>
#else
#include <sys/mman.h>
#endif
#ifndef T1111_SOURCE_ID
#define T1111_SOURCE_ID "unversioned"
#endif
extern "C" {
void t1111_v_arm_core(uint64_t*, unsigned char*);
void t1111_v_cpp_arm_core(uint64_t*, unsigned char*);
void t1111_f_arm_core(uint64_t*, unsigned char*);
void t1111_f_cpp_arm_core(uint64_t*, unsigned char*);
extern uint64_t t1111_v_last_rip, t1111_f_last_rip;
}
uint64_t t1111_v_coverage[186];
struct Range {uint64_t address, size; unsigned char data[8192];};
struct Snapshot {uint64_t header[4]; alignas(16) uint64_t state[96]; unsigned char context[160]; Range ranges[7];};
struct Case {Snapshot before, after;};
struct Write {uint64_t address, size, value;};
static Case cases[32];
static Write arm_writes[65536], cpp_writes[65536];
static unsigned arm_count, cpp_count, real_pass, mutation_pass;
static Case *current;
static unsigned char *arena_a, *arena_b;
static FILE *journal;
static const char *out_root,*in_root;
static bool failed;
static uint64_t preparation_ns, verification_ns;
static const unsigned guest_registers[] = {8,9,10,11,12,13,14,15,19,20,21,22,23,24,25,26,27};

static uint64_t now_ns() {
#ifdef __SWITCH__
    __asm__ __volatile__("isb" ::: "memory");
    uint64_t ticks=armGetSystemTick();
    __asm__ __volatile__("" ::: "memory");
    return armTicksToNs(ticks);
#else
    timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return uint64_t(t.tv_sec)*1000000000 + t.tv_nsec;
#endif
}
static void log_line(const char *format, ...) {
    char line[1024]; va_list args; va_start(args,format);
    vsnprintf(line,sizeof(line),format,args); va_end(args);
    if (journal) {fputs(line,journal); fflush(journal); fsync(fileno(journal));}
#ifdef __SWITCH__
    svcOutputDebugString(line,strlen(line));
#else
    fputs(line,stdout); fflush(stdout);
#endif
}
static void fail(const char *why, uint64_t a=0, uint64_t n=0) {
    failed=true; log_line("FAIL reason=%s address=%llx size=%llu\n",why,
                         (unsigned long long)a,(unsigned long long)n);
}
static bool contains(uint64_t start,uint64_t size,uint64_t a,unsigned n) {
    return a>=start && n<=size && a-start<=size-n;
}
void t1111_check_read(uint64_t a,unsigned n) {
    if (contains(0x1d3d000,8192,a,n)) return;
    for (auto &r:current->before.ranges) if(contains(r.address,r.size,a,n)) return;
    fail("read_outside_capture",a,n); exit(10);
}
void t1111_check_write(uint64_t a,unsigned n) {
    for(unsigned i=1;i<=3;i++) {
        auto &r=current->before.ranges[i]; if(contains(r.address,r.size,a,n))return;
    }
    fail("write_outside_capture",a,n); exit(11);
}
static void trace(Write *output,unsigned &count,uint64_t a,unsigned n,uint64_t v) {
    if(count>=65536 || (n!=2 && n!=4)) {fail("trace_capacity_or_width",a,n);exit(12);}
    output[count++]={a,n,v&((1ull<<(n*8))-1)};
}
extern "C" void t1111_trace_arm_write(uint64_t a,unsigned n,uint64_t v) {trace(arm_writes,arm_count,a,n,v);}
void t1111_trace_cpp_write(uint64_t a,unsigned n,uint64_t v) {trace(cpp_writes,cpp_count,a,n,v);}

static bool fixture(unsigned index,unsigned char *buffer,size_t capacity) {
    auto &id=fixtures[index]; if(id.size>capacity)return false;
    char path[512]; snprintf(path,sizeof(path),"%s/%s",in_root,id.name);
    FILE *f=fopen(path,"rb"); if(!f){fail("fixture_open",index);return false;}
    bool ok=fread(buffer,1,id.size,f)==id.size && fgetc(f)==EOF; fclose(f);
    if(!ok){fail("fixture_size",index);return false;}
    uint64_t hash=0xcbf29ce484222325ull;
    for(uint64_t i=0;i<id.size;i++)hash=(hash^buffer[i])*0x100000001b3ull;
    if(hash!=id.fnv){fail("fixture_checksum",index);return false;}
#ifdef __SWITCH__
    unsigned char sha[32]; sha256CalculateHash(sha,buffer,id.size);
    if(memcmp(sha,id.sha,32)){fail("fixture_sha256",index);return false;}
#endif
    return true;
}
static bool load_snapshot(unsigned index,Snapshot &out) {
    unsigned char raw[20000]; if(!fixture(index,raw,sizeof(raw)))return false;
    size_t cursor=0, bytes=fixtures[index].size;
    auto take=[&](void *p,size_t n){if(n>bytes-cursor)return false;memcpy(p,raw+cursor,n);cursor+=n;return true;};
    if(!take(out.header,32)||!take(out.state,768)||!take(out.context,160))return false;
    if(out.header[0]!=0x5431303837000001ull || out.header[3]>1)return false;
    for(auto &r:out.ranges){uint64_t header[3];if(!take(header,24))return false;
        r.address=header[0];r.size=header[1];
        if(header[2]!=1||r.size>8192||!contains(0,ARENA_SPAN,r.address,r.size)||!take(r.data,r.size))return false;
    }
    return cursor==bytes;
}
static void setup(const Snapshot &x,unsigned char *arena,uint64_t *state,unsigned char *context) {
    for(auto &r:x.ranges)memcpy(arena+r.address,r.data,r.size);
    memcpy(state,x.state,768);memcpy(context,x.context,160);state[28]=(uint64_t)arena;
}
static bool same_state(const uint64_t *a,const unsigned char *ca,const uint64_t *b,const unsigned char *cb) {
    for(unsigned reg:guest_registers)if(a[reg]!=b[reg]){fail("guest_register",reg);return false;}
    if(a[31]!=b[31]||memcmp(ca,cb,160)){fail("flags_or_context");return false;}
    if(memcmp(a+32,b+32,512)){fail("simd");return false;}
    return true;
}
// Canonical outputs omit host scratch/platform registers. Every consumed guest field
// and every captured byte is serialized explicitly, with no native struct padding.
static bool save_trace(unsigned id,unsigned variant,const Write *writes,unsigned count) {
    static_assert(sizeof(Write)==24,"write record must have no padding");
    size_t n=32+count*24; auto raw=(unsigned char*)malloc(n),copy=(unsigned char*)malloc(n);
    if(!raw||!copy){free(raw);free(copy);fail("trace_output_allocation");return false;}
    uint64_t header[4]={0x5431313131570001ull,id,variant,count};
    memcpy(raw,header,32);memcpy(raw+32,writes,count*24);
    char path[512];snprintf(path,sizeof(path),"%s/case-%02u-%s.writes",out_root,id,variant?"cpp":"arm64");
    FILE *f=fopen(path,"wb");bool ok=false;
    if(f){ok=fwrite(raw,1,n,f)==n && fflush(f)==0 && fsync(fileno(f))==0;ok=fclose(f)==0 && ok;}
    f=fopen(path,"rb");if(f){ok=fread(copy,1,n,f)==n && fgetc(f)==EOF && ok;fclose(f);}else ok=false;
    if(!ok||memcmp(raw,copy,n)){fail("trace_output_roundtrip");ok=false;}
    free(raw);free(copy);return ok;
}
static bool save_output(unsigned id,unsigned path,const uint64_t *state,const unsigned char *ctx,unsigned char *arena) {
    unsigned char raw[20000], roundtrip[20000]; size_t n=0;
    auto put=[&](const void *p,size_t size){if(n+size>sizeof(raw))return false;memcpy(raw+n,p,size);n+=size;return true;};
    uint64_t header[4]={0x5431313131000001ull,id,path,0x6053af};put(header,32);
    for(unsigned reg:guest_registers)put(state+reg,8);
    put(state+31,8);put(state+32,512);put(ctx,160);
    for(auto &r:current->before.ranges){put(&r.address,8);put(&r.size,8);put(arena+r.address,r.size);}
    char file[512];snprintf(file,sizeof(file),"%s/case-%02u-%s.bin",out_root,id,path?"cpp":"arm64");
    FILE *f=fopen(file,"wb");if(!f){fail("output_open");return false;}
    bool ok=fwrite(raw,1,n,f)==n && fflush(f)==0 && fsync(fileno(f))==0;ok=fclose(f)==0 && ok;
    f=fopen(file,"rb");if(!f){fail("roundtrip_open");return false;}
    ok=fread(roundtrip,1,n,f)==n && fgetc(f)==EOF && ok;fclose(f);
    if(!ok||memcmp(raw,roundtrip,n)){fail("strict_output_roundtrip");return false;}
    return true;
}
static bool verify(unsigned id,int mutation,bool save) {
    auto &x=current->before; auto &y=current->after;
    alignas(16) uint64_t sa[96],sb[96];unsigned char ca[160],cb[160];
    setup(x,arena_a,sa,ca);setup(x,arena_b,sb,cb);
    if(mutation>=0){
        static uint64_t mutation_rng;
        if(mutation==0)mutation_rng=0x1087abcd;
        for(unsigned k=0;k<8192;k++){
            mutation_rng^=mutation_rng<<13;mutation_rng^=mutation_rng>>7;mutation_rng^=mutation_rng<<17;
            arena_a[x.ranges[0].address+k]=arena_b[x.ranges[0].address+k]=mutation_rng;
        }
        sa[22]=sb[22]=mutation_rng%33;sa[11]=sb[11]=uint32_t(mutation_rng>>32);
    }
    arm_count=cpp_count=0;t1111_v_last_rip=0;
    t1111_v_arm_core(sa,ca);if(t1111_v_last_rip!=0x6053af){fail("arm_exit_rip");return false;}
    t1111_v_last_rip=0;t1111_v_cpp_arm_core(sb,cb);
    if(t1111_v_last_rip!=0x6053af){fail("cpp_exit_rip");return false;}
    if(!same_state(sa,ca,sb,cb))return false;
    if(arm_count!=cpp_count||memcmp(arm_writes,cpp_writes,arm_count*sizeof(Write))){fail("ordered_writes",id,mutation);return false;}
    for(auto &r:x.ranges)if(memcmp(arena_a+r.address,arena_b+r.address,r.size)){fail("memory_difference",r.address,r.size);return false;}
    if(mutation<0){
        if(!same_state(sa,ca,y.state,y.context))return false;
        for(auto &r:y.ranges)if(memcmp(arena_a+r.address,r.data,r.size)){fail("captured_output_difference",r.address,r.size);return false;}
        if(save && (!save_output(id,0,sa,ca,arena_a)||!save_output(id,1,sb,cb,arena_b)||!save_trace(id,0,arm_writes,arm_count)||!save_trace(id,1,cpp_writes,cpp_count)))return false;
        real_pass++;
    } else mutation_pass++;
    return true;
}
static void *allocate_arena() {
#ifdef __SWITCH__
    return malloc(ARENA_SPAN);
#else
    void *p=mmap(nullptr,ARENA_SPAN,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
    return p==MAP_FAILED?nullptr:p;
#endif
}
extern "C" int t1111_probe_run(const char *input_root,const char *output_root,unsigned soak_seconds) {
    out_root=output_root; in_root=input_root;
    char path[512];snprintf(path,sizeof(path),"%s/probe.log",output_root);journal=fopen(path,"wx");
    if(!journal)return 2;
    log_line("T1111 source=%s parent=48a27eb8 states=32 mutations=4096 arena_span=%llu\n",T1111_SOURCE_ID,(unsigned long long)ARENA_SPAN);
    log_line("LIMIT standalone core only; no game, frame, renderer or FPS claim; host scratch excluded; all consumed fields and strict binary output roundtrip checked\n");
#ifdef __SWITCH__
    log_line("PLATFORM Switch2 counter_hz=%llu heap_override=%llu\n",(unsigned long long)armGetSystemTickFreq(),(unsigned long long)envGetHeapOverrideSize());
#else
    log_line("PLATFORM Linux validation only; no physical Switch claim\n");
#endif
    uint64_t begin=now_ns();
    unsigned char tables[8192];if(!fixture(0,tables,sizeof(tables)))return 3;
    for(unsigned i=0;i<32;i++){
        if(!load_snapshot(1+2*i,cases[i].before)||!load_snapshot(2+2*i,cases[i].after)){fail("snapshot_parse",i);return 4;}
        if(cases[i].before.header[3]!=0||cases[i].after.header[3]!=1||memcmp(cases[i].before.header+1,cases[i].after.header+1,16)){fail("snapshot_pair",i);return 5;}
    }
    arena_a=(unsigned char*)allocate_arena();arena_b=(unsigned char*)allocate_arena();
    if(!arena_a||!arena_b){fail("arena_allocation",ARENA_SPAN);return 6;}
    memcpy(arena_a+0x1d3d000,tables,8192);memcpy(arena_b+0x1d3d000,tables,8192);
    preparation_ns=now_ns()-begin;begin=now_ns();
    for(unsigned i=0;i<32;i++){
        current=&cases[i];if(!verify(i,-1,true))return 7;
        for(int seed=0;seed<128;seed++)if(!verify(i,seed,false))return 8;
        log_line("VERIFY case=%u real=PASS mutations=128 ordered_writes=PASS roundtrip=PASS\n",i);
    }
    unsigned covered=0;for(auto hit:t1111_v_coverage)covered+=hit!=0;
    verification_ns=now_ns()-begin;
    if(covered!=186){fail("coverage",covered);return 9;}
    log_line("VERIFICATION PASS real=%u mutations=%u covered=%u/186 preparation_ns=%llu verification_ns=%llu\n",real_pass,mutation_pass,covered,(unsigned long long)preparation_ns,(unsigned long long)verification_ns);
    // Only uninstrumented entrypoints are timed. Both include state import/export
    // and C++ includes the full guest ABI adapter. Restores/checks/logging are outside.
    uint64_t empty_sum=0,empty_min=UINT64_MAX,empty_max=0;
    for(unsigned i=0;i<256;i++){uint64_t t=now_ns(),delta=now_ns()-t;empty_sum+=delta;if(delta<empty_min)empty_min=delta;if(delta>empty_max)empty_max=delta;}
    log_line("TIMER empty_brackets=256 min_ns=%llu max_ns=%llu sum_ns=%llu subtraction=NONE\n",(unsigned long long)empty_min,(unsigned long long)empty_max,(unsigned long long)empty_sum);
    for(unsigned round=0;round<8;round++){
        uint64_t arm_ns=0,cpp_ns=0,restore_ns=0;unsigned calls=0;
        for(unsigned i=0;i<32;i++)for(unsigned rep=0;rep<128;rep++){
            alignas(16) uint64_t sa[96],sb[96];unsigned char ca[160],cb[160];
            uint64_t t=now_ns();setup(cases[i].before,arena_a,sa,ca);setup(cases[i].before,arena_b,sb,cb);restore_ns+=now_ns()-t;
            if((round+rep)&1){t=now_ns();t1111_f_cpp_arm_core(sb,cb);cpp_ns+=now_ns()-t;t=now_ns();t1111_f_arm_core(sa,ca);arm_ns+=now_ns()-t;}
            else {t=now_ns();t1111_f_arm_core(sa,ca);arm_ns+=now_ns()-t;t=now_ns();t1111_f_cpp_arm_core(sb,cb);cpp_ns+=now_ns()-t;}
            calls++;
        }
        log_line("TIMING round=%u calls_per_path=%u arm_ns=%llu cpp_ns=%llu restore_ns=%llu order=%s verifier=OFF adapter=INCLUDED local_core_only=1\n",round,calls,(unsigned long long)arm_ns,(unsigned long long)cpp_ns,(unsigned long long)restore_ns,round&1?"BA/AB":"AB/BA");
    }
    begin=now_ns();unsigned cycles=0;
    while((now_ns()-begin)/1000000000<soak_seconds){
        for(unsigned i=0;i<32;i++){current=&cases[i];if(!verify(i,-1,false))return 10;}
        cycles++;if(cycles%10==0)log_line("SOAK seconds=%llu cycles=%u real_replays=%u PASS\n",(unsigned long long)((now_ns()-begin)/1000000000),cycles,real_pass);
#ifdef __SWITCH__
        svcSleepThread(1000000000);
#else
        sleep(1);
#endif
    }
    log_line("RESULT %s real=%u mutations=%u covered=%u/186 soak_requested=%u soak_elapsed_ns=%llu output_roundtrip=PASS local_core_only=1\n",failed?"FAIL":"PASS",real_pass,mutation_pass,covered,soak_seconds,(unsigned long long)(now_ns()-begin));
    int rc=failed?1:0;if(fclose(journal))rc=11;journal=nullptr;return rc;
}
