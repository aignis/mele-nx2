// Host test for runtime/bare/ooz (P-D37): decompress every compressed chunk of real ME1 LE
// packages with the portable build and check sizes; optionally compare a raw block against a
// reference file produced by the original ooz.exe (real SSE intrinsics).
//
//   ooz_test.exe <ref.ooz> <ref.out> <pkg.xxx>...
#define OOZ_HOST 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern "C" void *ooz_malloc(size_t n) { return malloc(n); }
extern "C" void ooz_free(void *p) { free(p); }
#include "../../runtime/bare/ooz/ooz_glue.cpp"

static unsigned char *slurp(const char *path, size_t *n) {
    FILE *f = fopen(path, "rb");
    if (!f) return 0;
    fseek(f, 0, SEEK_END); *n = (size_t)ftell(f); fseek(f, 0, SEEK_SET);
    unsigned char *b = (unsigned char *)malloc(*n + 64);
    fread(b, 1, *n, f); fclose(f);
    return b;
}
static uint32_t rd32(const unsigned char *p) { uint32_t v; memcpy(&v, p, 4); return v; }

int main(int argc, char **argv) {
    int fails = 0, blocks = 0;
    setvbuf(stdout, 0, _IONBF, 0);
    if (argc >= 3) {
        size_t n1, n2;
        unsigned char *in = slurp(argv[1], &n1), *ref = slurp(argv[2], &n2);
        if (!in || !ref) { printf("FAIL cannot read ref files\n"); return 1; }
        size_t raw; memcpy(&raw, in, 8);
        unsigned char *out = (unsigned char *)malloc(raw + 128);
        memset(out + raw, 0xA5, 128);
        long long r = me1_ooz_decompress(in + 8, n1 - 8, out, raw);
        int ok = r == (long long)raw && raw == n2 && !memcmp(out, ref, raw);
        for (size_t i = 0; i < raw && i < n2; i++)
            if (out[i] != ref[i]) { printf("  first diff at 0x%zx: %02x vs %02x\n", i, out[i], ref[i]); break; }
        for (int i = 0; i < 128; i++)
            if (out[raw + i] != 0xA5) { printf("  overrun at +%d\n", i); ok = 0; break; }
        if (raw != n2) printf("  size %zu vs ref %zu\n", raw, n2);
        printf("%s ref block: %lld bytes\n", ok ? "PASS" : "FAIL", r);
        fails += !ok;
    }
    // UE3 compressed chunks: tag 0x9E2A83C1, block size, comp, uncomp, then {comp,uncomp} pairs.
    for (int a = 3; a < argc; a++) {
        size_t n; unsigned char *d = slurp(argv[a], &n);
        if (!d) { printf("FAIL cannot read %s\n", argv[a]); fails++; continue; }
        int fb = 0, fbk = 0;
        uint64_t h = 1469598103934665603ull;
        for (size_t o = 0; o + 24 <= n; o++) {
            if (rd32(d + o) != 0x9E2A83C1u || rd32(d + o + 4) != 0x20000u * 2) continue;
            uint32_t comp = rd32(d + o + 8), unc = rd32(d + o + 12);
            if (comp == 0 || unc == 0 || o + 16 + comp > n) continue;
            uint32_t nb = (unc + 0x3FFFF) / 0x40000;
            size_t src = o + 16 + 8 * (size_t)nb;
            for (uint32_t b = 0; b < nb && src < n; b++) {
                uint32_t c = rd32(d + o + 16 + 8 * b), u = rd32(d + o + 20 + 8 * b);
                if (src + c > n) break;
                unsigned char *out = (unsigned char *)malloc(u + 64);
                long long r = me1_ooz_decompress(d + src, c, out, u);
                blocks++; fbk++;
                if (r == (long long)u) for (uint32_t i = 0; i < u; i++) h = (h ^ out[i]) * 1099511628211ull;
                if (r != (long long)u) { fb++; if (fb < 4) printf("  block @0x%zx: %lld != %u\n", src, r, u); }
                free(out);
                src += c;
            }
            o = src - 1;
        }
        printf("%s %s: %d blocks, %d failed, fnv=%016llx\n", fb ? "FAIL" : "PASS", argv[a], fbk, fb,
               (unsigned long long)h);
        fails += fb;
        free(d);
    }
    printf("%s overall (%d blocks)\n", fails ? "FAIL" : "PASS", blocks);
    return fails != 0;
}
