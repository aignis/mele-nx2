/* me1-sw2 hardware probe (Switch 2, kaiHEN, libounce): driver.
 *
 * Runs 14 blocks in order, each in its own thread with a watchdog (5 s, 20 s for the
 * heavy ones). Every block's lines are appended to sdmc:/probe.txt and the file is
 * closed before the next block starts, so a hang or a reboot loses at most the block
 * that caused it. Format: "[run N] ..." header, "[seccion]" + "clave=valor" lines,
 * closed by "bloque=<name> estado=OK|ERROR|TIMEOUT". The screen shows a per-block summary
 * (L/R pages, + exits). If the console does not come up the probe still writes the log.
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "probe.h"

__thread Out *t_out;
ProbeIni g_ini;

u64 now_ns(void) { return armTicksToNs(armGetSystemTick()); }

/* ---------------------------------------------------------------- output */
static void out_write_pending(Out *o);
static void out_append(Out *o, const char *s, size_t n) {
    mutexLock(&o->lock);
    if (o->len + n + 1 > o->cap) {
        size_t nc = o->cap ? o->cap * 2 : 16384;
        while (nc < o->len + n + 1) nc *= 2;
        char *nb = realloc(o->buf, nc);
        if (!nb) { mutexUnlock(&o->lock); return; }
        o->buf = nb; o->cap = nc;
    }
    memcpy(o->buf + o->len, s, n);
    o->len += n;
    o->buf[o->len] = 0;
    mutexUnlock(&o->lock);
}

void outf(const char *fmt, ...) {
    if (!t_out) return;
    char line[1024];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    if (n < 0) return;
    if ((size_t)n >= sizeof line) n = sizeof line - 1;
    out_append(t_out, line, (size_t)n);
    out_write_pending(t_out);   /* write-through: a kill/hang must not lose the line */
}

void kv(const char *key, const char *fmt, ...) {
    char val[900];
    va_list ap; va_start(ap, fmt);
    vsnprintf(val, sizeof val, fmt, ap);
    va_end(ap);
    outf("%s=%s\n", key, val);
}

void kv_rc(const char *key, Result rc) {
    outf("%s=0x%x %s\n", key, (unsigned)rc, R_SUCCEEDED(rc) ? "ok" : "fail");
}

void block_error(const char *fmt, ...) {
    if (!t_out) return;
    char msg[160];
    va_list ap; va_start(ap, fmt);
    vsnprintf(msg, sizeof msg, fmt, ap);
    va_end(ap);
    outf("error=%s\n", msg);
    mutexLock(&t_out->lock);
    if (!t_out->error[0]) snprintf(t_out->error, sizeof t_out->error, "%s", msg);
    mutexUnlock(&t_out->lock);
}

void summary(const char *fmt, ...) {
    if (!t_out || t_out->nsummary >= 6) return;
    va_list ap; va_start(ap, fmt);
    vsnprintf(t_out->summary[t_out->nsummary++], 96, fmt, ap);
    va_end(ap);
}

static void file_append(const char *s, size_t n) {
    FILE *f = fopen(PROBE_LOG, "a");
    if (!f) return;
    fwrite(s, 1, n, f);
    fflush(f);
    fsync(fileno(f));
    fclose(f);
}

/* Crash breadcrumbs use a separate tiny file and a close per marker.  In
 * particular, do not route these through the buffered per-block output: the
 * marker must reach the SD before the next instruction that may fault. */
int probe_mark(const char *tag) {
    FILE *f = fopen("sdmc:/probe.partial", "a");
    if (!f) return 0;
    int ok = fprintf(f, "%s\n", tag) >= 0;
    if (fflush(f) != 0) ok = 0;
    if (fclose(f) != 0) ok = 0;
    return ok;
}

void userAppInit(void) {
    probe_mark("APPINIT_OK");
}

static void file_appendf(const char *fmt, ...) {
    char line[512];
    va_list ap; va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    if (n > 0) file_append(line, (size_t)n < sizeof line ? (size_t)n : sizeof line - 1);
}

/* write what the block has produced and not yet written */
static void out_write_pending(Out *o) {   /* forward-declared above */
    mutexLock(&o->lock);
    if (o->len > o->flushed) {
        file_append(o->buf + o->flushed, o->len - o->flushed);
        o->flushed = o->len;
    }
    mutexUnlock(&o->lock);
}

void out_checkpoint(void) { if (t_out) out_write_pending(t_out); }

/* ---------------------------------------------------------------- probe.ini */
static void trim(char *s) {
    size_t n = strlen(s);
    while (n && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t')) s[--n] = 0;
    size_t i = 0;
    while (s[i] == ' ' || s[i] == '\t') i++;
    if (i) memmove(s, s + i, strlen(s + i) + 1);
}

static int load_ini(char *note, size_t note_sz) {
    snprintf(g_ini.dump, sizeof g_ini.dump, "sdmc:/me1");
    g_ini.bigfile[0] = 0;
    g_ini.nxlink[0] = 0;
    g_ini.seconds = 3;
    FILE *f = fopen(PROBE_INI, "r");
    if (!f) {
        snprintf(note, note_sz, "probe.ini=ausente (valores por defecto)");
    } else {
        char line[400];
        while (fgets(line, sizeof line, f)) {
            trim(line);
            if (!line[0] || line[0] == '#' || line[0] == ';') continue;
            char *eq = strchr(line, '=');
            if (!eq) continue;
            *eq = 0;
            char *k = line, *v = eq + 1;
            trim(k); trim(v);
            if (!strcmp(k, "dump")) snprintf(g_ini.dump, sizeof g_ini.dump, "%s", v);
            else if (!strcmp(k, "bigfile")) snprintf(g_ini.bigfile, sizeof g_ini.bigfile, "%s", v);
            else if (!strcmp(k, "nxlink")) snprintf(g_ini.nxlink, sizeof g_ini.nxlink, "%s", v);
            else if (!strcmp(k, "seconds")) { int s = atoi(v); if (s > 0 && s <= 60) g_ini.seconds = s; }
        }
        fclose(f);
        snprintf(note, note_sz, "probe.ini=leido");
    }
    if (!g_ini.bigfile[0])
        snprintf(g_ini.bigfile, sizeof g_ini.bigfile, "%s/BioGame/CookedOrbis/RefShaderCache-Orbis.xxx", g_ini.dump);
    return f != NULL;
}

static int next_run_number(void) {
    FILE *f = fopen(PROBE_LOG, "r");
    if (!f) return 1;
    int last = 0;
    char line[512];
    while (fgets(line, sizeof line, f)) {
        int n;
        if (sscanf(line, "[run %d]", &n) == 1 && n > last) last = n;
    }
    fclose(f);
    return last + 1;
}

/* ---------------------------------------------------------------- blocks */
typedef struct {
    const char *name;
    void (*fn)(void);
    int timeout_s;
    int needs_screen_off;  /* runs inside the GPU window: the text console is released */
} Block;

static const Block k_blocks[] = {
    {"entorno", blk_entorno, 5, 0},
    {"memoria", blk_memoria, 20, 0},
    {"cpu_hilos", blk_cpu, 20, 0},
    {"hid", blk_hid, 5, 0},
    {"audio", blk_audio, 5, 0},
    {"es", blk_es, 20, 0},
    {"red", blk_red, 5, 0},
    {"tiempo", blk_tiempo, 5, 0},
    {"pesado", blk_pesado, 60, 0},   /* 3 heavy steps, each logged before it starts */
    /* GPU window: the 5 Vulkan blocks run consecutively at the end with the text
     * console released, because consoleInit retains the GSV root and hides the GPU
     * from vkEnumeratePhysicalDevices.  The driver releases the console once on
     * entry and re-inits it once on exit (a single window). */
    {"vulkan", blk_vulkan, 20, 1},
    {"features", blk_features, 5, 1},
    {"limites", blk_limites, 5, 1},
    {"formatos", blk_formatos, 5, 1},
    {"presentacion", blk_presentacion, 20, 1},
};
#define NBLOCKS (sizeof k_blocks / sizeof k_blocks[0])

typedef struct { const Block *b; Out *o; } BlockArg;

static void block_thread(void *arg) {
    BlockArg *ba = arg;
    t_out = ba->o;
    ba->b->fn();
}

typedef struct { char name[24]; char estado[12]; char lines[6][96]; int n; } SummaryRow;
static SummaryRow g_rows[NBLOCKS];

static int g_console = 0;

static void screen_progress(const char *fmt, ...) {
    if (!g_console) return;
    va_list ap; va_start(ap, fmt);
    vprintf(fmt, ap);
    va_end(ap);
    consoleUpdate(NULL);
}

static void run_block(size_t idx) {
    const Block *b = &k_blocks[idx];
    char mark[64];
    Out *o = calloc(1, sizeof *o);          /* leaked on timeout: a stuck thread may still write */
    mutexInit(&o->lock);
    BlockArg *ba = calloc(1, sizeof *ba);
    ba->b = b; ba->o = o;
    snprintf(mark, sizeof mark, "SEC%02u_BEGIN", (unsigned)(idx + 1));
    probe_mark(mark);
    file_appendf("[%s]\n", b->name);
    screen_progress("[%2u/%u] %-13s ... ", (unsigned)(idx + 1), (unsigned)NBLOCKS, b->name);

    Thread t;
    const char *estado = "OK";
    char detalle[200] = "";
    u64 t0 = now_ns();
    Result rc = threadCreate(&t, block_thread, ba, NULL, 1024 * 1024, 0x2C, -2);
    if (R_SUCCEEDED(rc)) rc = threadStart(&t);
    if (R_FAILED(rc)) {
        estado = "ERROR";
        snprintf(detalle, sizeof detalle, "threadCreate/Start rc=0x%x", (unsigned)rc);
    } else {
        rc = waitSingleHandle(t.handle, (u64)b->timeout_s * 1000000000ull);
        if (R_VALUE(rc) == KERNELRESULT(TimedOut)) {
            estado = "TIMEOUT";
            snprintf(detalle, sizeof detalle, "watchdog %d s", b->timeout_s);
        } else {
            threadWaitForExit(&t);
            threadClose(&t);
            free(ba);
            mutexLock(&o->lock);
            if (o->error[0]) { estado = "ERROR"; snprintf(detalle, sizeof detalle, "%s", o->error); }
            mutexUnlock(&o->lock);
        }
    }
    u64 ms = (now_ns() - t0) / 1000000ull;
    if (!strcmp(estado, "TIMEOUT")) {
        snprintf(mark, sizeof mark, "SEC%02u_TIMEOUT", (unsigned)(idx + 1));
        probe_mark(mark);
    }
    out_write_pending(o);
    if (detalle[0]) file_appendf("bloque=%s estado=%s ms=%llu detalle=%s\n\n", b->name, estado, (unsigned long long)ms, detalle);
    else file_appendf("bloque=%s estado=%s ms=%llu\n\n", b->name, estado, (unsigned long long)ms);
    if (!strcmp(estado, "OK")) {
        snprintf(mark, sizeof mark, "SEC%02u_OK", (unsigned)(idx + 1));
        probe_mark(mark);
    } else if (strcmp(estado, "TIMEOUT")) {
        snprintf(mark, sizeof mark, "SEC%02u_FAIL 0x%08x", (unsigned)(idx + 1), (unsigned)rc);
        probe_mark(mark);
    }

    SummaryRow *r = &g_rows[idx];
    snprintf(r->name, sizeof r->name, "%s", b->name);
    snprintf(r->estado, sizeof r->estado, "%s", estado);
    mutexLock(&o->lock);
    r->n = o->nsummary;
    for (int i = 0; i < o->nsummary; i++) snprintf(r->lines[i], 96, "%s", o->summary[i]);
    mutexUnlock(&o->lock);
    screen_progress("%s\n", estado);
    if (strcmp(estado, "TIMEOUT")) { free(o->buf); free(o); }
}

/* ---------------------------------------------------------------- pager */
static void show_summary(PadState *pad) {
    if (!g_console) return;
    padConfigureInput(8, HidNpadStyleSet_NpadStandard);
    padInitializeAny(pad);
    probe_mark("PAD_OK");
    const int per_page = 4;
    int pages = (int)((NBLOCKS + per_page - 1) / per_page), page = 0, redraw = 1;
    while (appletMainLoop()) {
        padUpdate(pad);
        u64 down = padGetButtonsDown(pad);
        if (down & HidNpadButton_Plus) break;
        if (down & HidNpadButton_R) { page = (page + 1) % pages; redraw = 1; }
        if (down & HidNpadButton_L) { page = (page + pages - 1) % pages; redraw = 1; }
        if (redraw) {
            consoleClear();
            printf("me1-sw2 probe v%s  pagina %d/%d  (L/R pagina, + salir)\n", PROBE_VERSION, page + 1, pages);
            printf("log: %s\n\n", PROBE_LOG);
            for (int i = page * per_page; i < (page + 1) * per_page && i < (int)NBLOCKS; i++) {
                printf("%2d %-13s %s\n", i + 1, g_rows[i].name, g_rows[i].estado);
                for (int j = 0; j < g_rows[i].n; j++) printf("     %s\n", g_rows[i].lines[j]);
                printf("\n");
            }
            redraw = 0;
        }
        consoleUpdate(NULL);
    }
}

int main(int argc, char **argv) {
    probe_mark("MAIN");
    g_argc = argc;
    g_argv = argv;
    PadState pad;

    g_console = consoleInit(NULL) != NULL;
    probe_mark("CONSOLE_OK");

    if (!probe_mark("BOOT") && g_console) {
        printf("BOOT (probe.partial no disponible)\n");
        consoleUpdate(NULL);
    }
    if (!probe_mark("SD_OK") && g_console) {
        printf("SD_OK no confirmado (probe.partial no disponible)\n");
        consoleUpdate(NULL);
    }

    /* Capture stderr (Vulkan driver / validation output) to the SD so it survives a reboot. */
    if (freopen("sdmc:/probe_stderr.log", "w", stderr)) {
        file_appendf("stderr=sdmc:/probe_stderr.log\n");
    } else {
        file_appendf("stderr=sin redirigir (freopen fallo)\n");
    }

    char ini_note[96];
    load_ini(ini_note, sizeof ini_note);
    int run = next_run_number();
    file_appendf("[run %d] version=%s fecha=%s %s\n", run, PROBE_VERSION, __DATE__, __TIME__);
    file_appendf("%s dump=%s bigfile=%s nxlink=%s seconds=%d pantalla=%s\n\n", ini_note, g_ini.dump,
                 g_ini.bigfile, g_ini.nxlink[0] ? g_ini.nxlink : "-", g_ini.seconds, g_console ? "SI" : "NO");
    screen_progress("me1-sw2 probe v%s  run %d\n%s\nlog: %s\n\n", PROBE_VERSION, run, ini_note, PROBE_LOG);

    int gpu_window = 0;
    for (size_t i = 0; i < NBLOCKS; i++) {
        if (k_blocks[i].needs_screen_off && !gpu_window) {
            /* entering the GPU window: release the text console once so Vulkan sees the GPU */
            screen_progress("[%2u/%u] %-13s ... (pantalla cedida a Vulkan)\n", (unsigned)(i + 1),
                            (unsigned)NBLOCKS, k_blocks[i].name);
            if (g_console) { consoleExit(NULL); g_console = 0; }
            gpu_window = 1;
        } else if (!k_blocks[i].needs_screen_off && gpu_window) {
            probe_mark("CONSOLE_REINIT");
            g_console = consoleInit(NULL) != NULL;
            probe_mark("CONSOLE_REINIT_OK");
            gpu_window = 0;
        }
        run_block(i);
    }
    if (gpu_window) {
        probe_mark("CONSOLE_REINIT");
        g_console = consoleInit(NULL) != NULL;
        probe_mark("CONSOLE_REINIT_OK");
    }
    file_appendf("[fin run %d]\n\n", run);
    screen_progress("\nfin. Pulsa + para ver el resumen.\n");
    show_summary(&pad);
    if (g_console) consoleExit(NULL);
    return 0;
}
