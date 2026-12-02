#include <assert.h>
#include "lift_nro_io.c"

#define GCN_SIG "b2d220f547fa3aad9700d30ac1a8e012d63f2e9c02dae18b1539afd57aa9c554"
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
    assert(strstr(snapshot, "SHEPARD_REGION first\n"));
    assert(!strstr(snapshot, "SHEPARD_REGION overwrite"));
    assert(strstr(snapshot, "MOVIE_ROUTE_SUMMARY gpu=30 fallback=10 last_flip=40\n"));
    assert(strstr(snapshot, "MOVIE_FIRST reason=disabled flip=4 detail=0x2 result=0x0\n"));
    assert(strstr(snapshot, "MOVIE_REASON name=disabled count=5\n"));
    assert(strstr(snapshot, "MOVIE_REASON name=init count=6\n"));
    assert(strstr(snapshot, "MOVIE_PS_HASH flip=42 addr=0x56c24200 gcn_bytes=172 gcn_sha256="
                  GCN_SIG " spirv_bytes=6444 spirv_guard=" SPIRV_SIG "\n"));
    assert(!strstr(snapshot, "MOVIE_PS_HASH flip=43"));
    assert(strstr(snapshot, "MOVIE_REASON name=ps_hash count=2\n"));
    assert(!strstr(snapshot, "MOVIE_ROUTE flip=8 "));
    assert(strstr(snapshot, "MOVIE_ROUTE flip=9 route=gpu\n"));
    assert(strstr(snapshot, "MOVIE_ROUTE flip=40 route=fallback\n"));
    partial = NULL;
    return __real_fclose(f);
}

int main(void) {
    assert(!lift_diag_enabled());
    for (uint64_t flip = 1; flip <= 40; ++flip) {
        lift_perf_movie_reason(flip, flip % 4 ? LIFT_MOVIE_GPU : (flip % 8 ? LIFT_MOVIE_DISABLED : LIFT_MOVIE_INIT), flip % 8 ? 2 : 1, -1 * (int)(flip % 8 == 0));
        lift_perf_movie_route(flip, flip % 4 != 0);
    }
    // An attempt can fail before the old completed-route counter is reached.
    lift_perf_movie_reason(41, LIFT_MOVIE_INIT, 1, -1);
<<<<<<< HEAD
    lift_perf_shepard_sample("SHEPARD_REGION first");
    lift_perf_shepard_sample("SHEPARD_REGION overwrite");
=======
    LiftMoviePsFingerprint shader = {0x56c24200, 6444, 172, GCN_SIG, SPIRV_SIG};
    lift_perf_movie_reason(42, LIFT_MOVIE_PS_HASH, 0, 0);
    lift_perf_movie_ps_hash(42, &shader);
    shader.address += 0x100;
    shader.gcn_sha256[0] = '0';
    lift_perf_movie_reason(43, LIFT_MOVIE_PS_HASH, 0, 0);
    lift_perf_movie_ps_hash(43, &shader);
>>>>>>> 4b2a8af (Record the first rejected movie shader fingerprints)
    assert(!open_count && !notices);
    lift_perf_dump();
    assert(open_count == 1 && !partial);
    puts("MOVIE_ROUTE RAM PASS");
}
