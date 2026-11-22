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
    char snapshot[8192];
    assert(f == partial);
    rewind(f);
    size_t n = fread(snapshot, 1, sizeof snapshot - 1, f);
    snapshot[n] = 0;
    assert(strstr(snapshot, "SHADER_PACKAGE compiles=4294967297 hits=0 misses=0 entries=112 strict=1 target=switch2-aarch64-libounce\n"));
    assert(strstr(snapshot, "PIPELINE_CACHE calls=4294967298 hits=0 entries=0 host_live=4294967299 host_peak=4294967300 create_ns=0 loaded=0 saved=4294967301 rejected=0 io=0 driver_retry=0 load=loaded save=saved\n"));
    assert(strstr(snapshot, "UPLOAD_BATCH cuts=2 retries=2 exhausted=3 oversized=1 preparation_failures=1 calls=100 bytes=4294967297\n"));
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
