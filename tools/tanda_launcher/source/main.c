/*
 * Switch 2 batch (tanda) NRO launcher for me1-sw2 (libounce / ounce-devkit).
 * Reads NRO paths from /switch/tanda/lista.txt, tracks index in estado.txt,
 * logs progress to resumen.txt, and chains NROs via envSetNextLoad().
 */
#include <ctype.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#include <switch.h>

#define TANDA_DIR "/switch/tanda"
#define LISTA_PATH TANDA_DIR "/lista.txt"
#define ESTADO_PATH TANDA_DIR "/estado.txt"
#define RESUMEN_PATH TANDA_DIR "/resumen.txt"
#define DEFAULT_SELF_PATH "/switch/tanda_launcher.nro"

#define MAX_NROS 64
#define MAX_PATH_LEN 512
#define CANCEL_WINDOW_NS (2000ULL * 1000ULL * 1000ULL)
#define POLL_SLEEP_NS 16000000LL

static char g_nros[MAX_NROS][MAX_PATH_LEN];

static u64 now_ns(void) {
    return armTicksToNs(armGetSystemTick());
}

/* Strip leading/trailing whitespace and CR/LF in place. */
static char *trim_line(char *s) {
    while (*s && isspace((unsigned char)*s)) s++;
    size_t len = strlen(s);
    while (len > 0 && isspace((unsigned char)s[len - 1])) {
        s[--len] = '\0';
    }
    return s;
}

/* Write a formatted entry to resumen.txt and flush immediately. */
static void log_resumen(const char *mode, const char *fmt, ...) {
    FILE *f = fopen(RESUMEN_PATH, mode);
    if (!f) return;
    va_list ap;
    va_start(ap, fmt);
    vfprintf(f, fmt, ap);
    va_end(ap);
    fflush(f);
    fclose(f);
}

/* Load NRO paths from lista.txt, ignoring empty lines and '#' comments. */
static int load_lista(const char *path, char items[][MAX_PATH_LEN], int max_items) {
    FILE *f = fopen(path, "r");
    if (!f) return -1;

    char line[MAX_PATH_LEN + 64];
    int count = 0;
    while (fgets(line, sizeof(line), f)) {
        char *p = trim_line(line);
        if (*p == '\0' || *p == '#') continue;
        if (count >= max_items) break;
        if (strlen(p) >= MAX_PATH_LEN) {
            fclose(f);
            return -2;
        }
        snprintf(items[count], MAX_PATH_LEN, "%s", p);
        count++;
    }
    fclose(f);
    return count;
}

/* Read the last active 0-based index from estado.txt, or -1 if missing/invalid. */
static int read_estado_index(const char *path) {
    FILE *f = fopen(path, "r");
    if (!f) return -1;

    char line[MAX_PATH_LEN + 64];
    int idx = -1;
    while (fgets(line, sizeof(line), f)) {
        char *p = trim_line(line);
        if (strncmp(p, "INDEX=", 6) == 0) {
            char *end = NULL;
            long v = strtol(p + 6, &end, 10);
            if (end != p + 6 && *end == '\0' && v >= 0 && v < MAX_NROS) {
                idx = (int)v;
            }
            break;
        }
    }
    fclose(f);
    return idx;
}

/* Persist current launcher state to estado.txt. */
static void write_estado(const char *path, int index, const char *nro_path, const char *status) {
    FILE *f = fopen(path, "w");
    if (!f) return;
    fprintf(f, "INDEX=%d\nCURRENT=%s\nSTATUS=%s\n",
            index, nro_path ? nro_path : "", status ? status : "");
    fflush(f);
    fclose(f);
}

/* Poll pad for B or + until timeout; returns true if canceled or applet exits. */
static bool wait_cancel_window(PadState *pad, u64 window_ns) {
    const u64 start = now_ns();
    while (appletMainLoop()) {
        padUpdate(pad);
        const u64 down = padGetButtonsDown(pad);
        if (down & (HidNpadButton_B | HidNpadButton_Plus)) {
            return true;
        }
        consoleUpdate(NULL);
        if ((now_ns() - start) >= window_ns) {
            return false;
        }
        svcSleepThread(POLL_SLEEP_NS);
    }
    return true;
}

/* Wait until the user presses + or B to exit cleanly. */
static void wait_exit_button(PadState *pad) {
    consoleUpdate(NULL);
    while (appletMainLoop()) {
        padUpdate(pad);
        if (padGetButtonsDown(pad) & (HidNpadButton_Plus | HidNpadButton_B)) {
            break;
        }
        consoleUpdate(NULL);
        svcSleepThread(POLL_SLEEP_NS);
    }
}

static bool has_next_arg(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        if (argv[i] && strcmp(argv[i], "--next") == 0) {
            return true;
        }
    }
    return false;
}

int main(int argc, char **argv) {
    consoleInit(NULL);
    padConfigureInput(1, HidNpadStyleSet_NpadStandard);
    PadState pad;
    padInitializeDefault(&pad);

    char self_path[MAX_PATH_LEN];
    if (argc > 0 && argv && argv[0] && argv[0][0] && strlen(argv[0]) < sizeof(self_path)) {
        snprintf(self_path, sizeof(self_path), "%s", argv[0]);
    } else {
        snprintf(self_path, sizeof(self_path), "%s", DEFAULT_SELF_PATH);
    }

    mkdir("/switch", 0777);
    mkdir(TANDA_DIR, 0777);

    const bool resume_next = has_next_arg(argc, argv);
    const int count = load_lista(LISTA_PATH, g_nros, MAX_NROS);
    if (count < 0) {
        const char *why = (count == -2) ? "ruta demasiado larga en lista.txt" : "no se pudo abrir " LISTA_PATH;
        log_resumen(resume_next ? "a" : "w", "ERROR %s\n", why);
        printf("tanda_launcher: %s\nPulsa + o B para salir.\n", why);
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 1;
    }
    if (count == 0) {
        log_resumen(resume_next ? "a" : "w", "ERROR lista vacia (%s)\n", LISTA_PATH);
        printf("tanda_launcher: lista vacia en %s\nPulsa + o B para salir.\n", LISTA_PATH);
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 1;
    }

    int idx = 0;
    if (!resume_next) {
        log_resumen("w", "INICIO total=%d self=%s\n", count, self_path);
    } else {
        const int prev = read_estado_index(ESTADO_PATH);
        if (prev >= 0 && prev < count) {
            const Result last_rc = envGetLastLoadResult();
            log_resumen("a", "DONE [%d/%d] %s last_rc=0x%x\n",
                        prev + 1, count, g_nros[prev], last_rc);
            idx = prev + 1;
        } else {
            log_resumen("a", "WARN --next sin estado previo valido (prev=%d); inicio en 0\n", prev);
            idx = 0;
        }
    }

    if (idx >= count) {
        write_estado(ESTADO_PATH, count, "", "COMPLETED");
        log_resumen("a", "TANDA_COMPLETADA total=%d\n", count);
        printf("TANDA_COMPLETADA (%d/%d).\nPulsa + o B para salir.\n", count, count);
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 0;
    }

    const char *nro_path = g_nros[idx];
    printf("[%d/%d] %s\n", idx + 1, count, nro_path);
    printf("Lanzando en 2 s... Pulsa B o + para cancelar.\n");
    consoleUpdate(NULL);

    if (wait_cancel_window(&pad, CANCEL_WINDOW_NS)) {
        write_estado(ESTADO_PATH, idx, nro_path, "CANCELED");
        log_resumen("a", "CANCELED [%d/%d] %s\n", idx + 1, count, nro_path);
        printf("\nCancelado por el usuario.\nPulsa + o B para salir.\n");
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 0;
    }

    if (!envHasNextLoad()) {
        write_estado(ESTADO_PATH, idx, nro_path, "ERROR_NO_NEXTLOAD");
        log_resumen("a", "ERROR [%d/%d] %s envHasNextLoad=false\n", idx + 1, count, nro_path);
        printf("ERROR: envHasNextLoad() devolvio false.\nPulsa + o B para salir.\n");
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 1;
    }

    char next_args[MAX_PATH_LEN * 2 + 32];
    const int n = snprintf(next_args, sizeof(next_args),
                           "\"%s\" --tanda-return \"%s\"", nro_path, self_path);
    if (n < 0 || (size_t)n >= sizeof(next_args)) {
        write_estado(ESTADO_PATH, idx, nro_path, "ERROR_ARGS_TOO_LONG");
        log_resumen("a", "ERROR [%d/%d] %s argumentos demasiado largos\n", idx + 1, count, nro_path);
        printf("ERROR: argumentos demasiado largos para envSetNextLoad.\nPulsa + o B para salir.\n");
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 1;
    }

    write_estado(ESTADO_PATH, idx, nro_path, "RUNNING");
    log_resumen("a", "LAUNCH [%d/%d] %s\n", idx + 1, count, nro_path);

    const Result rc = envSetNextLoad(nro_path, next_args);
    if (R_FAILED(rc)) {
        write_estado(ESTADO_PATH, idx, nro_path, "ERROR_SET_NEXTLOAD");
        log_resumen("a", "ERROR [%d/%d] %s envSetNextLoad rc=0x%x\n", idx + 1, count, nro_path, rc);
        printf("ERROR: envSetNextLoad fallo (rc=0x%x).\nPulsa + o B para salir.\n", rc);
        wait_exit_button(&pad);
        consoleExit(NULL);
        return 1;
    }

    consoleExit(NULL);
    return 0;
}
