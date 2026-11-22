#include <assert.h>
#include "lift_nro_io.c"

#define GCN_SIG "e90a49c88bc6e473ef88343878e0827f031ff18ed149ec567cabaab211671ab7"
#define SPIRV_SIG "13e74b3efb223d2ec8327cdfef9b3a96fa246dbbd63f7fd1c5b95596f9e8d882"

static FILE *partial;
static unsigned open_count, notices;
void svcSleepThread(int64_t ns) { (void)ns; }
void svcOutputDebugString(const char *s, size_t n) { (void)s; (void)n; ++notices; }

FILE *__wrap_fopen(const char *name, const char *mode) {
    assert(!partial && strstr(name, ".partial") && !strcmp(mode, "a"));
    ++open_count;
    return partial = tmpfile();
}

int __real_fclose(FILE *f);
int __wrap_fclose(FILE *f) {
    char snapshot[16384];
    assert(f == partial);
    rewind(f);
    size_t n = fread(snapshot, 1, sizeof snapshot - 1, f);
    snapshot[n] = 0;
    assert(strstr(snapshot,"TEXTURE_CACHE budget=16777216 resident=4000000 peak=4294967302 hits=9 local_hits=0 uploads=10 upload_bytes=4294967303"));
    assert(strstr(snapshot,"gpu_live=4294967306 gpu_peak=8589934612 gpu_allocated=8589934612 gpu_freed=4294967306 allocations=10 frees=5 source_live=1234"));
    assert(strstr(snapshot,"WORK_TOTAL jobs=5 failed=1 last_flip=2268 wall_ns=4294967304 cpu_ns=4294967305 cpu_invalid=0"));
    assert(strstr(snapshot,"WORK_PHASE name=cleanup wall_ns=4294967304 cpu_ns=4294967305"));
    assert(strstr(snapshot, "SHADER_PACKAGE compiles=4294967297 hits=0 misses=0 entries=112 strict=1 target=switch2-aarch64-libounce\n"));
    assert(strstr(snapshot, "PIPELINE_CACHE calls=4294967298 hits=0 entries=0 host_live=4294967299 host_peak=4294967300 create_ns=0 loaded=0 saved=4294967301 rejected=0 io=0 driver_retry=0 load=loaded save=saved\n"));
    assert(strstr(snapshot, "UPLOAD_BATCH cuts=2 retries=2 exhausted=3 oversized=1 preparation_failures=1 calls=100 bytes=4294967297\n"));
    assert(strstr(snapshot, "SHADER_REQUEST_RAM bytes=4294967297 limit_rejections=0 dump_errors=0 negative_hits=4294967298 negative_invalidations=0\n"));
    assert(strstr(snapshot, "SHADER_REASON name=code_absent count=4294967299 first=1 complete=1 flip=4294967300 registers=53248 reads_ok=77 reads_failed=1 path=sdmc:/me1/shader-miss-123-code.me1req\n"));
    assert(strstr(snapshot, "SHADER_REASON name=variant_incompatible count=7 "));
    assert(strstr(snapshot, "SHADER_REASON name=contract count=8 "));
    assert(strstr(snapshot, "MOVIE_ROUTE_SUMMARY gpu=30 fallback=10 last_flip=40\n"));
    assert(strstr(snapshot, "MOVIE_FIRST reason=ps_hash flip=42 detail=0xe90a49c88bc6e473 result=0x0\n"));
    assert(strstr(snapshot, "MOVIE_REASON name=disabled count=5\n"));
    assert(strstr(snapshot, "MOVIE_REASON name=init count=6\n"));
    assert(strstr(snapshot, "MOVIE_PS_HASH flip=42 addr=0x56c24200 gcn_bytes=172 gcn_sha256="
                  GCN_SIG " spirv_bytes=6444 spirv_guard=" SPIRV_SIG "\n"));
    assert(!strstr(snapshot, "MOVIE_PS_HASH flip=43"));
    assert(strstr(snapshot, "MOVIE_REASON name=ps_hash count=3\n"));
    assert(!strstr(snapshot, "MOVIE_ROUTE flip=8 "));
    assert(strstr(snapshot, "MOVIE_ROUTE flip=9 route=gpu\n"));
    assert(strstr(snapshot, "MOVIE_ROUTE flip=40 route=fallback\n"));
    partial = NULL;
    return __real_fclose(f);
}

int main(void) {
    assert(!lift_diag_enabled());
    LiftCacheCounters caches = {0};
    caches.shader_compiles=4294967297ull; caches.package_entries=112; caches.strict=1;
    caches.pipeline_calls=4294967298ull; caches.host_live=4294967299ull; caches.host_peak=4294967300ull; caches.disk_saved=4294967301ull;
    strcpy(caches.target,"switch2-aarch64-libounce"); strcpy(caches.load_state,"loaded"); strcpy(caches.save_state,"saved");
    caches.shader_request_bytes=4294967297ull;caches.shader_negative_hits=4294967298ull;
    caches.shader_reasons[0]=4294967299ull;caches.shader_reasons[1]=7;caches.shader_reasons[2]=8;
    caches.shader_request_seen[0]=1;caches.shader_request_complete[0]=1;caches.shader_request_flip[0]=4294967300ull;
    caches.shader_request_regs[0]=53248;caches.shader_request_reads_ok[0]=77;caches.shader_request_reads_failed[0]=1;
    strcpy(caches.shader_request_path[0],"sdmc:/me1/shader-miss-123-code.me1req");
    caches.texture_budget=16777216;caches.texture_resident=4000000;caches.texture_peak=4294967302ull;
    caches.texture_gpu_live=4294967306ull;caches.texture_gpu_allocated=8589934612ull;caches.texture_gpu_freed=4294967306ull;
    caches.texture_gpu_peak=8589934612ull;caches.texture_allocations=10;caches.texture_frees=5;caches.texture_source_live=1234;
    caches.texture_hits=9;caches.texture_uploads=10;caches.texture_upload_bytes=4294967303ull;
    caches.work_jobs=5;caches.work_failed=1;caches.work_last_flip=2268;
    caches.work_wall_ns=4294967304ull;caches.work_cpu_ns=4294967305ull;
    caches.work_phase_wall[10]=4294967304ull;caches.work_phase_cpu[10]=4294967305ull;
    lift_perf_cache_counters(&caches);
    assert(open_count==0 && g_cache_counters.host_peak==4294967300ull);
    LiftMoviePsFingerprint first = {0x56c24200, 6444, 172, GCN_SIG, SPIRV_SIG};
    lift_perf_movie_reason(42, LIFT_MOVIE_PS_HASH, 0xe90a49c88bc6e473ull, 0);
    lift_perf_movie_ps_hash(42, &first);
    for (uint64_t flip = 1; flip <= 40; ++flip) {
        lift_perf_movie_reason(flip, flip % 4 ? LIFT_MOVIE_GPU : (flip % 8 ? LIFT_MOVIE_DISABLED : LIFT_MOVIE_INIT), flip % 8 ? 2 : 1, -1 * (int)(flip % 8 == 0));
        lift_perf_movie_route(flip, flip % 4 != 0);
    }
    // An attempt can fail before the old completed-route counter is reached.
    lift_perf_movie_reason(41, LIFT_MOVIE_INIT, 1, -1);
    LiftMoviePsFingerprint shader = {0x56c24200, 6444, 172, GCN_SIG, SPIRV_SIG};
    lift_perf_movie_reason(42, LIFT_MOVIE_PS_HASH, 0, 0);
    lift_perf_movie_ps_hash(42, &shader);
    shader.address += 0x100;
    shader.gcn_sha256[0] = '0';
    lift_perf_movie_reason(43, LIFT_MOVIE_PS_HASH, 0, 0);
    lift_perf_movie_ps_hash(43, &shader);
    assert(!open_count && !notices);
    LiftUploadCounters uploads = {2, 2, 3, 1, 1, 100, UINT64_C(4294967297)};
    lift_perf_upload_counters(&uploads);
    assert(!open_count && !notices);
    lift_perf_dump();
    assert(open_count == 1 && !partial);
    puts("MOVIE_ROUTE RAM PASS");
}
