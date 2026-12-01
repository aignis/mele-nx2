#include "telemetry-contract.h"
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

static Me1CachedTelemetryV2 sample = {ME1_CACHED_ABI_V2, 0, 0, 0, 2, 6, 3, 14, 0, 0, 0};
static int ok = 1;
static char last_log[512];

int me1_cached_configure(unsigned x) {
 sample.requested = x;
 sample.effective = x;
 return 1;
}

int me1_cached_snapshot_v2(Me1CachedTelemetryV2 *p) {
 if (!ok) return 0;
 *p = sample;
 return 1;
}

int me1_cached_snapshot(Me1CachedTelemetry *p) {
 if (!ok) return 0;
 p->abi = ME1_CACHED_ABI_V1;
 p->requested = sample.requested;
 p->effective = sample.effective;
 p->fallback = sample.fallback;
 p->upload_type = sample.upload_type;
 p->upload_flags = sample.upload_flags;
 p->download_type = sample.download_type;
 p->download_flags = sample.download_flags;
 p->xxh3_bytes = sample.xxh3_bytes;
 p->frames = sample.frames;
 return 1;
}

void lift_overlay_log(const char *fmt, ...) {
 va_list ap;
 va_start(ap, fmt);
 vsnprintf(last_log, sizeof last_log, fmt, ap);
 va_end(ap);
}

int main(int argc, char **argv) {
 (void)argv;
 char b[512];
 unsigned mode = argc > 1 ? 1u : 0u;

 /* Initial line before any window */
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest UNKNOWN Staging UNKNOWN MiB/frame"));

 /* Selector validation and freeze */
 assert(me1_cached_ui_select(mode));
 assert(!me1_cached_ui_select(2));
 me1_cached_ui_choice_line(b, sizeof b);
 assert(strstr(b, mode ? "Upload cached < ON >" : "Upload cached < OFF >"));
 assert(me1_cached_ui_freeze());
 assert(!me1_cached_ui_select(!mode));

 /* First sample: UNKNOWN for both rates (no previous window) */
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest UNKNOWN Staging UNKNOWN MiB/frame"));
 assert(strstr(last_log, "abi=2"));
 assert(strstr(last_log, "valid=0"));

 /* Second sample: shared window of 2 frames: 9 MiB guest (4.500 MiB/f), 2 MiB staging (1.000 MiB/f) */
 sample.guest_xxh3_bytes = 9ull * 1048576ull;
 sample.xxh3_bytes = 2ull * 1048576ull;
 sample.frames = 2;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, mode ? "Cached ON effective ON U 2/0x6 D 3/0xe Guest 4.500 Staging 1.000 MiB/frame"
                       : "Cached OFF effective OFF U 2/0x6 D 3/0xe Guest 4.500 Staging 1.000 MiB/frame"));
 assert(strstr(last_log, "delta_bytes=2097152 delta_guest_bytes=9437184 delta_frames=2 valid=1"));

 /* Third sample: zero-byte staging delta, non-zero guest delta over 4 frames -> both valid on shared window */
 sample.guest_xxh3_bytes += 4ull * 1048576ull;
 sample.frames += 4;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest 1.000 Staging 0.000 MiB/frame"));
 assert(strstr(last_log, "delta_bytes=0 delta_guest_bytes=4194304 delta_frames=4 valid=1"));

 /* Zero-frame window + fallback + UNKNOWN upload type -> both rates UNKNOWN */
 sample.fallback = 1;
 sample.upload_type = ME1_CACHED_UNKNOWN;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "fallback U UNKNOWN D 3/0xe Guest UNKNOWN Staging UNKNOWN MiB/frame"));
 assert(strstr(last_log, "delta_frames=0 valid=0"));

 /* Guest counter rollback invalidates BOTH rates on shared window */
 sample.guest_xxh3_bytes -= 1048576ull;
 sample.xxh3_bytes += 1048576ull;
 sample.frames += 2;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest UNKNOWN Staging UNKNOWN MiB/frame"));
 assert(strstr(last_log, "valid=0"));

 /* ABI version mismatch rejected */
 sample.abi = ME1_CACHED_ABI_V1;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "effective UNKNOWN U UNKNOWN D UNKNOWN Guest UNKNOWN Staging UNKNOWN MiB/frame"));

 /* Snapshot failure rejected */
 sample.abi = ME1_CACHED_ABI_V2;
 ok = 0;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "effective UNKNOWN U UNKNOWN D UNKNOWN Guest UNKNOWN Staging UNKNOWN MiB/frame"));

 /* Recovery after failure starts clean baseline (first valid sample is UNKNOWN, next is valid) */
 ok = 1;
 sample.fallback = 0;
 sample.upload_type = 2;
 sample.frames = 10;
 sample.guest_xxh3_bytes = 100ull * 1048576ull;
 sample.xxh3_bytes = 20ull * 1048576ull;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest UNKNOWN Staging UNKNOWN MiB/frame"));

 sample.frames = 12;
 sample.guest_xxh3_bytes = 105ull * 1048576ull;
 sample.xxh3_bytes = 23ull * 1048576ull;
 me1_cached_ui_window();
 me1_cached_ui_line(b, sizeof b);
 assert(strstr(b, "Guest 2.500 Staging 1.500 MiB/frame"));

 return 0;
}
