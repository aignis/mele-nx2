#include "../../runtime/switch/source/overlay.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    overlay_log_append("HELLO 123\n", 10);
    overlay_log_append("overlay test!", 13);
    struct overlay_snapshot snap;
    overlay_snapshot(&snap);
    if (strcmp(snap.lines[18], "HELLO 123") || strcmp(snap.lines[19], "overlay test!")) return 3;
    enum { W = 240, H = 320, MAX = OVERLAY_LINES * OVERLAY_COLS * 8 * 4 };
    struct overlay_rect *rects = calloc(MAX, sizeof(*rects));
    unsigned char *pixels = calloc(W * H * 3, 1);
    if (!rects || !pixels) return 4;
    size_t n = overlay_rects(&snap, rects, MAX, W, H);
    if (!n || n > MAX) return 5;
    for (size_t i = 0; i < n; ++i)
        for (unsigned y = rects[i].y; y < rects[i].y + rects[i].h; ++y)
            for (unsigned x = rects[i].x; x < rects[i].x + rects[i].w; ++x)
                memset(pixels + (y * W + x) * 3, 255, 3);
    FILE *f = fopen(argv[1], "wb");
    if (!f) return 6;
    fprintf(f, "P6\n%d %d\n255\n", W, H);
    if (fwrite(pixels, 1, W * H * 3, f) != W * H * 3 || fclose(f)) return 7;
    for (int i = 0; i < 25; ++i) overlay_log_append("x\n", 2);
    overlay_snapshot(&snap);
    for (int i = 0; i < 19; ++i) if (strcmp(snap.lines[i], "x")) return 8;
    if (snap.lines[19][0]) return 9;
    free(rects); free(pixels);
    return 0;
}
