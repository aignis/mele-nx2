#include "telemetry-contract.h"
#include <stddef.h>
#include <stdio.h>
#include <string.h>

_Static_assert(ME1_CACHED_ABI_V2 == 2u, "ME1_CACHED_ABI_V2 must be 2");
_Static_assert(sizeof(Me1CachedTelemetryV2) == 56u, "Me1CachedTelemetryV2 layout mismatch");
_Static_assert(offsetof(Me1CachedTelemetryV2, xxh3_bytes) == 32u, "xxh3_bytes offset mismatch");
_Static_assert(offsetof(Me1CachedTelemetryV2, frames) == 40u, "frames offset mismatch");
_Static_assert(offsetof(Me1CachedTelemetryV2, guest_xxh3_bytes) == 48u, "guest_xxh3_bytes offset mismatch");

extern void lift_overlay_log(const char *, ...);
static unsigned choice, frozen;
static Me1CachedTelemetryV2 prev;
static int valid;
static char line[256] = "Cached OFF effective UNKNOWN U UNKNOWN D UNKNOWN Guest UNKNOWN Staging UNKNOWN MiB/frame";

int me1_cached_ui_select(unsigned v) {
 if (frozen || v > 1) return 0;
 choice = v;
 return 1;
}

void me1_cached_ui_choice_line(char *out, size_t n) {
 snprintf(out, n, "Upload cached < %s >%s", choice ? "ON" : "OFF", frozen ? " frozen" : "");
}

int me1_cached_ui_freeze(void) {
 if (frozen) return 1;
 if (!me1_cached_configure(choice)) return 0;
 frozen = 1;
 valid = 0;
 lift_overlay_log("CACHED_CONFIG requested=%u frozen=1", choice);
 return 1;
}

void me1_cached_ui_window(void) {
 Me1CachedTelemetryV2 t;
 if (!me1_cached_snapshot_v2(&t) || t.abi != ME1_CACHED_ABI_V2) {
  valid = 0;
  snprintf(line, sizeof line, "Cached %s effective UNKNOWN U UNKNOWN D UNKNOWN Guest UNKNOWN Staging UNKNOWN MiB/frame", choice ? "ON" : "OFF");
  return;
 }
 char u[48], d[48], guest_rate[48], staging_rate[48];
 if (t.upload_type == ME1_CACHED_UNKNOWN) snprintf(u, sizeof u, "UNKNOWN");
 else snprintf(u, sizeof u, "%u/0x%x", t.upload_type, t.upload_flags);
 if (t.download_type == ME1_CACHED_UNKNOWN) snprintf(d, sizeof d, "UNKNOWN");
 else snprintf(d, sizeof d, "%u/0x%x", t.download_type, t.download_flags);

 int rates_ok = valid && t.frames > prev.frames && t.xxh3_bytes >= prev.xxh3_bytes && t.guest_xxh3_bytes >= prev.guest_xxh3_bytes;
 uint64_t delta_frames = (valid && t.frames >= prev.frames) ? (t.frames - prev.frames) : 0;
 uint64_t delta_staging = (valid && t.xxh3_bytes >= prev.xxh3_bytes) ? (t.xxh3_bytes - prev.xxh3_bytes) : 0;
 uint64_t delta_guest = (valid && t.guest_xxh3_bytes >= prev.guest_xxh3_bytes) ? (t.guest_xxh3_bytes - prev.guest_xxh3_bytes) : 0;

 if (rates_ok) {
  snprintf(guest_rate, sizeof guest_rate, "%.3f", (double)delta_guest / (double)delta_frames / 1048576.0);
  snprintf(staging_rate, sizeof staging_rate, "%.3f", (double)delta_staging / (double)delta_frames / 1048576.0);
 } else {
  snprintf(guest_rate, sizeof guest_rate, "UNKNOWN");
  snprintf(staging_rate, sizeof staging_rate, "UNKNOWN");
 }

 snprintf(line, sizeof line, "Cached %s effective %s%s U %s D %s Guest %s Staging %s MiB/frame",
          t.requested ? "ON" : "OFF",
          t.effective ? "ON" : "OFF",
          t.fallback ? " fallback" : "",
          u, d, guest_rate, staging_rate);

 lift_overlay_log(
     "CACHED_WINDOW abi=%u requested=%u effective=%u fallback=%u upload=%s download=%s xxh3_bytes=%llu guest_xxh3_bytes=%llu frames=%llu delta_bytes=%llu delta_guest_bytes=%llu delta_frames=%llu valid=%d",
     t.abi, t.requested, t.effective, t.fallback, u, d,
     (unsigned long long)t.xxh3_bytes,
     (unsigned long long)t.guest_xxh3_bytes,
     (unsigned long long)t.frames,
     (unsigned long long)delta_staging,
     (unsigned long long)delta_guest,
     (unsigned long long)delta_frames,
     rates_ok);

 prev = t;
 valid = 1;
}

void me1_cached_ui_line(char *out, size_t n) {
 snprintf(out, n, "%s", line);
}

#ifdef __SWITCH__
#include <switch.h>
/* Called by existing selector before any renderer initialization. */
int me1_cached_ui_boot_selector(void *state) {
 PadState *pad = (PadState *)state;
 consoleInit(NULL);
 while (appletMainLoop()) {
  padUpdate(pad);
  u64 down = padGetButtonsDown(pad);
  if (down & (HidNpadButton_Left | HidNpadButton_Right)) me1_cached_ui_select(!choice);
  char text[96];
  me1_cached_ui_choice_line(text, sizeof text);
  printf("\x1b[2J\x1b[H%s\nIzquierda/derecha: elegir. A: confirmar.\n", text);
  consoleUpdate(NULL);
  if (down & HidNpadButton_A) {
   if (!me1_cached_ui_freeze()) {
    printf("ERROR: cached configure rejected\n");
    consoleUpdate(NULL);
    continue;
   }
   while (appletMainLoop()) {
    padUpdate(pad);
    if (!padGetButtons(pad)) break;
    svcSleepThread(16666667);
   }
   consoleExit(NULL);
   return 1;
  }
  svcSleepThread(16666667);
 }
 consoleExit(NULL);
 return 0;
}
#endif
