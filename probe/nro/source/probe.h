/* me1-sw2 hardware probe for Switch 2 (kaiHEN, libounce): shared declarations. */
#pragma once
#include <stdarg.h>
#include <stddef.h>
#include <switch.h>

#define PROBE_VERSION "1.1"
#define PROBE_LOG     "sdmc:/probe.txt"
#define PROBE_INI     "sdmc:/probe.ini"

/* Per-block output: the block thread appends lines; the main thread writes them to
 * probe.txt when the block ends (or on timeout, whatever was produced so far).
 * out_checkpoint() writes the pending part immediately (before risky steps). */
typedef struct {
    char *buf;
    size_t len, cap, flushed;
    Mutex lock;
    char error[160];       /* first error, -> estado=ERROR detalle=... */
    char summary[6][96];   /* lines for the on-screen summary */
    int nsummary;
} Out;

extern __thread Out *t_out;

void outf(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void kv(const char *key, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
void kv_rc(const char *key, Result rc);          /* key=0x%x ok|fail */
void block_error(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void summary(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
void out_checkpoint(void);
int probe_mark(const char *tag);
void userAppInit(void);

/* settings from probe.ini */
typedef struct {
    char dump[256];
    char bigfile[320];
    char nxlink[64];
    int seconds;
} ProbeIni;
extern ProbeIni g_ini;

u64 now_ns(void);
extern int g_argc;
extern char **g_argv;

/* blocks (blocks.c, vulkan.c) */
void blk_entorno(void);
void blk_memoria(void);
void blk_cpu(void);
void blk_vulkan(void);
void blk_features(void);
void blk_limites(void);
void blk_formatos(void);
void blk_presentacion(void);
void blk_hid(void);
void blk_audio(void);
void blk_es(void);
void blk_red(void);
void blk_tiempo(void);
void blk_pesado(void);
