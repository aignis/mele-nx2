#include "telemetry-contract.h"
#include <assert.h>
#include <string.h>
static Me1CachedTelemetry sample={1,0,0,0,2,6,3,14,0,0};
static int ok=1;
int me1_cached_configure(unsigned x){sample.requested=x;return 1;}
int me1_cached_snapshot(Me1CachedTelemetry *p){*p=sample;return ok;}
void lift_overlay_log(const char *s,...){(void)s;}
int main(int argc,char **argv){(void)argv;char b[512];assert(me1_cached_ui_select(argc>1));assert(!me1_cached_ui_select(2));assert(me1_cached_ui_freeze());assert(!me1_cached_ui_select(1));me1_cached_ui_window();me1_cached_ui_line(b,sizeof b);assert(strstr(b,"UNKNOWN MiB/frame"));sample.xxh3_bytes=2097152;sample.frames=2;me1_cached_ui_window();me1_cached_ui_line(b,sizeof b);assert(strstr(b,"1.000 MiB/frame"));assert(strstr(b,argc>1?"Cached ON":"Cached OFF"));sample.fallback=1;sample.upload_type=ME1_CACHED_UNKNOWN;me1_cached_ui_window();me1_cached_ui_line(b,sizeof b);assert(strstr(b,"fallback U UNKNOWN"));ok=0;me1_cached_ui_window();me1_cached_ui_line(b,sizeof b);assert(strstr(b,"effective UNKNOWN"));ok=1;sample.frames=0;sample.xxh3_bytes=0;me1_cached_ui_window();me1_cached_ui_line(b,sizeof b);assert(strstr(b,"UNKNOWN MiB/frame"));return 0;}
