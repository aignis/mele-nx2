/* me1-sw2 probe: blocks 1-3 and 9-14 (everything except Vulkan). */
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>
#include <kaihen.h>
#include "probe.h"

#define MB (1024ull * 1024ull)

int g_argc;
char **g_argv;

static const char *applet_type_name(AppletType t) {
    switch (t) {
    case AppletType_Application: return "application";
    case AppletType_SystemApplication: return "system_application";
    case AppletType_LibraryApplet: return "library_applet";
    case AppletType_SystemApplet: return "system_applet";
    case AppletType_OverlayApplet: return "overlay_applet";
    case AppletType_None: return "none";
    default: return "default";
    }
}

static void info_kv(const char *key, u32 id) {
    u64 v = 0;
    kv(key, "llamando svcGetInfo id=%u", (unsigned)id);   /* logged BEFORE the call */
    Result rc = svcGetInfo(&v, id, CUR_PROCESS_HANDLE, 0);
    if (R_SUCCEEDED(rc)) kv(key, "%llu", (unsigned long long)v);
    else kv(key, "ERROR rc=0x%x", (unsigned)rc);
}

/* ================================================================ 1 entorno */
void blk_entorno(void) {
    u32 hos = hosversionGet();
    kv("hos_version", "%u.%u.%u", HOSVER_MAJOR(hos), HOSVER_MINOR(hos), HOSVER_MICRO(hos));

    probe_mark("B1_SETSYS");
    Result rc = setsysInitialize();
    if (R_SUCCEEDED(rc)) {
        SetSysFirmwareVersion fw;
        rc = setsysGetFirmwareVersion(&fw);
        if (R_SUCCEEDED(rc)) {
            kv("firmware", "%u.%u.%u", fw.major, fw.minor, fw.micro);
            kv("firmware_display", "%s", fw.display_version);
            summary("firmware %s (23.0.1 = soportado)", fw.display_version);
        } else kv_rc("firmware_rc", rc);
        setsysExit();
    } else {
        kv_rc("setsys_init_rc", rc);
        summary("firmware: setsys NO (hos %u.%u.%u)", HOSVER_MAJOR(hos), HOSVER_MINOR(hos), HOSVER_MICRO(hos));
    }

    Service ro, hen;
    probe_mark("B1_KAIHEN");
    rc = kaihenGetRoSession(&ro);
    kv_rc("kaihen_ro_session", rc);
    if (R_SUCCEEDED(rc)) {
        rc = kaihenOpenHomebrewSession(&ro, &hen);
        kv_rc("kaihen_homebrew_session", rc);
        if (R_SUCCEEDED(rc)) {
            HenStatus st;
            rc = henGetStatus(&hen, &st);
            kv_rc("hen_get_status", rc);
            if (R_SUCCEEDED(rc)) {
                kv("hen_protocol_version", "%u", st.protocol_version);
                kv("hen_header_protocol_version", "%u", (unsigned)HEN_PROTOCOL_VERSION);
                kv("hen_initialization_result", "0x%x", (unsigned)st.initialization_result);
                kv("hen_process_id", "%llu", (unsigned long long)st.process_id);
                summary("kaiHEN SI protocolo=%u init=0x%x", st.protocol_version, (unsigned)st.initialization_result);
            }
            u32 plugins = 0;
            if (R_SUCCEEDED(henGetPluginCount(&hen, &plugins))) kv("hen_plugins", "%u", plugins);
            serviceClose(&hen);
        }
    } else summary("kaiHEN NO (no lanzado desde hbloader?)");

    AppletType at = appletGetAppletType();
    kv("applet_type", "%s (%d)", applet_type_name(at), (int)at);
    summary("applet=%s", applet_type_name(at));
    kv("operation_mode", "%s", appletGetOperationMode() == AppletOperationMode_Console ? "dock" : "handheld");

    u64 pid = 0;
    if (R_SUCCEEDED(svcGetInfo(&pid, InfoType_ProgramId, CUR_PROCESS_HANDLE, 0)))
        kv("program_id", "%016llx", (unsigned long long)pid);
    u64 isapp = 0;
    rc = svcGetInfo(&isapp, InfoType_IsApplication, CUR_PROCESS_HANDLE, 0);
    if (R_SUCCEEDED(rc)) kv("is_application", "%llu", (unsigned long long)isapp);
    else kv_rc("is_application_rc", rc);

    probe_mark("B1_SET");
    rc = setInitialize();
    if (R_SUCCEEDED(rc)) {
        SetRegion reg;
        if (R_SUCCEEDED(setGetRegionCode(&reg))) kv("region_code", "%d", (int)reg);
        u64 lang = 0;
        if (R_SUCCEEDED(setGetSystemLanguage(&lang))) kv("system_language", "%.8s", (const char *)&lang);
        setExit();
    } else kv_rc("set_init_rc", rc);

    kv("is_nso", "%d", envIsNso());
    const char *li = envGetLoaderInfo();
    if (li) kv("loader_info", "%.*s", (int)(envGetLoaderInfoSize() > 200 ? 200 : envGetLoaderInfoSize()), li);
    else kv("loader_info", "-");
    kv("argc", "%d", g_argc);
    for (int i = 0; i < g_argc && i < 8; i++) kv("argv", "[%d] %s", i, g_argv[i]);
    kv("has_heap_override", "%d", envHasHeapOverride());
    if (envHasHeapOverride()) kv("loader_heap_override_bytes", "%llu", (unsigned long long)envGetHeapOverrideSize());
    kv("has_next_load", "%d", envHasNextLoad());
    kv("has_random_seed", "%d", envHasRandomSeed());
}

/* ================================================================ 2 memoria */
static int try_alloc(u64 bytes, int touch) {
    u8 *p = malloc((size_t)bytes);
    if (!p) return 0;
    if (touch) for (u64 i = 0; i < bytes; i += 4096) p[i] = (u8)i;
    free(p);
    return 1;
}

void blk_memoria(void) {
    info_kv("svc_total_memory", InfoType_TotalMemorySize);
    info_kv("svc_used_memory", InfoType_UsedMemorySize);
    info_kv("svc_total_non_system_memory", InfoType_TotalNonSystemMemorySize);
    info_kv("svc_used_non_system_memory", InfoType_UsedNonSystemMemorySize);
    info_kv("svc_heap_region_size", InfoType_HeapRegionSize);
    info_kv("svc_alias_region_size", InfoType_AliasRegionSize);
    info_kv("svc_aslr_region_size", InfoType_AslrRegionSize);
    info_kv("svc_stack_region_size", InfoType_StackRegionSize);
    info_kv("svc_system_resource_total", InfoType_SystemResourceSizeTotal);
    info_kv("svc_address_space_size", InfoType_AddressSpaceSize);
    /* svcGetSystemInfo(SystemInfoType_TotalPhysicalMemorySize) mata el proceso en
     * Switch 2 / kaiHEN (probe.txt run 2 termina tras svc_address_space_size sin
     * llegar a la linea siguiente), asi que no se llama. */
    kv("svc_system_total_physical", "NO_MEDIDO (svcGetSystemInfo mata el proceso en Switch 2 / kaiHEN, ver probe.txt run 2)");
    kv("loader_heap_override_bytes", "%llu", (unsigned long long)(envHasHeapOverride() ? envGetHeapOverrideSize() : 0));

    u64 total = 0;
    svcGetInfo(&total, InfoType_TotalMemorySize, CUR_PROCESS_HANDLE, 0);
    summary("total=%llu MB heap_override=%llu MB", (unsigned long long)(total / MB),
            (unsigned long long)((envHasHeapOverride() ? envGetHeapOverrideSize() : 0) / MB));

    /* malloc ladder last: only small steps here. The heap override is almost
     * committed (used ~9.59 GB of ~9.60 GB), so the big ladder lives in block 14
     * (blk_pesado). A FAIL here is malloc() returning NULL: log it and move on,
     * never touch enough pages to let the kernel kill the process. */
    static const u64 steps[] = {1, 16};
    u64 best = 0;
    for (size_t i = 0; i < sizeof steps / sizeof steps[0]; i++) {
        kv("malloc_step", "intentando %llu MB", (unsigned long long)steps[i]);
        int ok = try_alloc(steps[i] * MB, 1);
        kv("malloc_step", "%llu MB %s", (unsigned long long)steps[i], ok ? "ok" : "FAIL");
        if (!ok) break;
        best = steps[i];
    }
    kv("malloc_max_small_ladder_mb", "%llu", (unsigned long long)best);
    summary("malloc escalon <=16MB: max %llu MB (grande en bloque 14)", (unsigned long long)best);
}

/* ================================================================ 3 cpu / hilos */
typedef struct { volatile u32 core_seen; volatile int done; } SpinArg;

static void spin_thread(void *a) {
    SpinArg *s = a;
    u64 t0 = now_ns();
    u32 mask = 0;
    while (now_ns() - t0 < 2000000ull) mask |= 1u << (svcGetCurrentProcessorNumber() & 31);
    s->core_seen = mask;
    s->done = 1;
}

static u64 dep_loop(u64 n) {
    u64 x = n;
    __asm__ volatile("1: subs %0, %0, #1\n b.ne 1b" : "+r"(x) :: "cc");
    return x;
}

static Mutex g_mx;
static CondVar g_cv;
static volatile int g_flag;
static void cv_thread(void *a) {
    (void)a;
    mutexLock(&g_mx);
    g_flag = 1;
    condvarWakeOne(&g_cv);
    mutexUnlock(&g_mx);
}

void blk_cpu(void) {
    u64 coremask = 0, prio = 0;
    svcGetInfo(&coremask, InfoType_CoreMask, CUR_PROCESS_HANDLE, 0);
    svcGetInfo(&prio, InfoType_PriorityMask, CUR_PROCESS_HANDLE, 0);
    int ncores = __builtin_popcountll(coremask);
    kv("svc_core_mask", "0x%llx", (unsigned long long)coremask);
    kv("svc_core_count", "%d", ncores);
    kv("svc_priority_mask", "0x%llx", (unsigned long long)prio);
    kv("current_core", "%u", svcGetCurrentProcessorNumber());
    info_kv("svc_free_thread_count", InfoType_FreeThreadCount);
    kv("cpu_part", "NO_MEDIDO (MIDR_EL1 no es legible desde EL0)");
    kv("cntfrq_hz", "%llu", (unsigned long long)armGetSystemTickFreq());

    /* frequency estimate: a 1-cycle dependent subs/b.ne loop */
    u64 iters = 200000000ull, t0 = now_ns();
    dep_loop(iters);
    u64 dt = now_ns() - t0;
    if (dt) kv("cpu_mhz_estimado", "%llu (bucle dependiente, 1 iter/ciclo supuesto)", (unsigned long long)(iters * 1000ull / dt));

    static const int counts[] = {1, 2, 4, 6, 8};
    u32 cores_union = 0;
    int max_ok = 0;
    for (size_t c = 0; c < sizeof counts / sizeof counts[0]; c++) {
        int n = counts[c], made = 0;
        Thread th[8];
        SpinArg sa[8];
        memset(sa, 0, sizeof sa);
        u64 tc = now_ns();
        for (int i = 0; i < n; i++) {
            if (R_FAILED(threadCreate(&th[i], spin_thread, &sa[i], NULL, 64 * 1024, 0x2C, -2))) break;
            if (R_FAILED(threadStart(&th[i]))) { threadClose(&th[i]); break; }
            made++;
        }
        u64 create_us = (now_ns() - tc) / 1000ull;
        u32 seen = 0;
        for (int i = 0; i < made; i++) { threadWaitForExit(&th[i]); threadClose(&th[i]); seen |= sa[i].core_seen; }
        cores_union |= seen;
        kv("threads", "pedidos=%d creados=%d coste_total_us=%llu nucleos_vistos=0x%x", n, made,
           (unsigned long long)create_us, seen);
        if (made == n) max_ok = n;
    }
    kv("threads_max_ok_de_8", "%d", max_ok);
    kv("cores_observed_mask", "0x%x", cores_union);
    summary("nucleos svc=%d vistos=0x%x hilos ok=%d/8", ncores, cores_union, max_ok);

    /* futex-style wait, mutex + condvar */
    u32 word = 0;
    t0 = now_ns();
    Result rc = svcWaitForAddress(&word, ArbitrationType_WaitIfEqual, 0, 1000000ll);
    kv("svc_wait_for_address", "rc=0x%x %s espera_us=%llu", (unsigned)rc,
       R_VALUE(rc) == KERNELRESULT(TimedOut) ? "timeout_ok" : (R_SUCCEEDED(rc) ? "ok" : "fail"),
       (unsigned long long)((now_ns() - t0) / 1000ull));
    mutexInit(&g_mx);
    condvarInit(&g_cv);
    g_flag = 0;
    Thread ct;
    int cv_ok = 0;
    if (R_SUCCEEDED(threadCreate(&ct, cv_thread, NULL, NULL, 32 * 1024, 0x2C, -2)) && R_SUCCEEDED(threadStart(&ct))) {
        mutexLock(&g_mx);
        u64 tw = now_ns();
        while (!g_flag && now_ns() - tw < 1000000000ull) condvarWaitTimeout(&g_cv, &g_mx, 100000000ull);
        cv_ok = g_flag;
        mutexUnlock(&g_mx);
        threadWaitForExit(&ct);
        threadClose(&ct);
    }
    kv("mutex_condvar", "%s", cv_ok ? "PASS" : "FAIL");
}

/* ================================================================ 9 hid */
void blk_hid(void) {
    static const struct { HidNpadIdType id; const char *name; } ids[] = {
        {HidNpadIdType_Handheld, "handheld"}, {HidNpadIdType_No1, "p1"}, {HidNpadIdType_No2, "p2"},
        {HidNpadIdType_No3, "p3"}, {HidNpadIdType_No4, "p4"}, {HidNpadIdType_No5, "p5"},
        {HidNpadIdType_No6, "p6"}, {HidNpadIdType_No7, "p7"}, {HidNpadIdType_No8, "p8"}};
    probe_mark("HID_BEGIN");
    int connected = 0;
    HidNpadIdType first = HidNpadIdType_Handheld;
    u32 first_style = 0;
    for (size_t i = 0; i < sizeof ids / sizeof ids[0]; i++) {
        { char m[40]; snprintf(m, sizeof m, "HID_NPAD_%s", ids[i].name); probe_mark(m); }
        u32 st = hidGetNpadStyleSet(ids[i].id);
        probe_mark("HID_STYLE_OK");
        u32 dt = hidGetNpadDeviceType(ids[i].id);
        kv("npad", "%s style=0x%x device_type=0x%x %s", ids[i].name, st, dt, st ? "conectado" : "-");
        if (st) { if (!connected) { first = ids[i].id; first_style = st; } connected++; }
    }
    kv("npads_conectados", "%d", connected);
    kv("botones_sonda", "L R + (padGetButtonsDown)");
    summary("mandos conectados=%d", connected);
    if (!connected) return;

    HidNpadStyleTag tag = (first_style & HidNpadStyleTag_NpadHandheld) ? HidNpadStyleTag_NpadHandheld
                        : (first_style & HidNpadStyleTag_NpadFullKey) ? HidNpadStyleTag_NpadFullKey
                        : HidNpadStyleTag_NpadJoyDual;
    HidVibrationDeviceHandle vh[2];
    probe_mark("HID_VIB_INIT");
    Result rc = hidInitializeVibrationDevices(vh, 2, first, tag);
    Result rumble_rc = rc;
    kv_rc("rumble_init", rc);
    if (R_SUCCEEDED(rc)) {
        HidVibrationDeviceInfo vi;
        if (R_SUCCEEDED(hidGetVibrationDeviceInfo(vh[0], &vi))) kv("rumble_device", "type=%u position=%u", vi.type, vi.position);
    }
    HidSixAxisSensorHandle sh[2];
    probe_mark("HID_GYRO_HANDLES");
    rc = hidGetSixAxisSensorHandles(sh, (tag == HidNpadStyleTag_NpadJoyDual) ? 2 : 1, first, tag);
    kv_rc("gyro_handles", rc);
    if (R_SUCCEEDED(rc)) {
#ifdef PROBE_GYRO_START   /* start/stop del sensor: no probado en Switch 2, fuera por defecto */
        probe_mark("HID_GYRO_START");
        rc = hidStartSixAxisSensor(sh[0]);
        kv_rc("gyro_start", rc);
        probe_mark("HID_GYRO_STOP");
        if (R_SUCCEEDED(rc)) hidStopSixAxisSensor(sh[0]);
#else
        kv("gyro_start", "NO_PROBADO (protegido: PROBE_GYRO_START)");
#endif
    }
    summary("rumble=%s gyro=%s", R_SUCCEEDED(rumble_rc) ? "SI" : "NO", R_SUCCEEDED(rc) ? "SI" : "NO");
}

/* ================================================================ 10 audio */
void blk_audio(void) {
    probe_mark("AUDIO_INIT");
    Result rc = audoutInitialize();
    kv_rc("audout_init", rc);
    if (R_FAILED(rc)) { summary("audout NO rc=0x%x", (unsigned)rc); return; }
    probe_mark("AUDIO_QUERY");
    kv("audout_sample_rate", "%u", audoutGetSampleRate());
    kv("audout_channels", "%u", audoutGetChannelCount());
    kv("audout_pcm_format", "%d", (int)audoutGetPcmFormat());
    AudioOutState st;
    if (R_SUCCEEDED(audoutGetAudioOutState(&st))) kv("audout_state", "%d", (int)st);
    summary("audout SI %u Hz %u canales fmt=%d", audoutGetSampleRate(), audoutGetChannelCount(), (int)audoutGetPcmFormat());
    probe_mark("AUDIO_EXIT");
    audoutExit();
}

/* ================================================================ 11 e/s */
void blk_es(void) {
    struct stat st;
    probe_mark("ES_BEGIN");
    kv("dump", "%s %s", g_ini.dump, stat(g_ini.dump, &st) == 0 ? "existe" : "NO_EXISTE");
    kv("bigfile", "%s", g_ini.bigfile);
    kv("mmap", "NO (newlib/libounce no ofrece mmap de ficheros; solo lectura a buffer)");
    probe_mark("ES_STAT");
    if (stat(g_ini.bigfile, &st) != 0) {
        block_error("bigfile no encontrado: %s", g_ini.bigfile);
        summary("E/S: bigfile NO encontrado");
    } else {
        kv("bigfile_bytes", "%lld", (long long)st.st_size);
        probe_mark("ES_FOPEN");
        FILE *f = fopen(g_ini.bigfile, "rb");     /* read only: the dump is never written */
        if (!f) block_error("fopen rb errno=%d", errno);
        else {
            probe_mark("ES_SEQ_READ");
            size_t bs = 8 * MB;
            u8 *buf = malloc(bs);
            u64 got = 0, t0 = now_ns();
            while (buf) {
                size_t n = fread(buf, 1, bs, f);
                got += n;
                if (n < bs || now_ns() - t0 > 12000000000ull) break;
            }
            u64 dt = now_ns() - t0;
            double mbs = dt ? (double)got / (double)MB / ((double)dt / 1e9) : 0;
            kv("seq_read", "bytes=%llu ms=%llu MBps=%.1f", (unsigned long long)got, (unsigned long long)(dt / 1000000ull), mbs);
            if (mbs > 0) kv("seq_read_227MB_estimado_s", "%.1f", 227.0 / mbs);
            summary("lectura secuencial %.1f MB/s (227 MB ~ %.1f s)", mbs, mbs > 0 ? 227.0 / mbs : 0.0);
            probe_mark("ES_RANDOM_READ");
            /* random 64 KiB reads */
            u64 span = (u64)st.st_size > 65536 ? (u64)st.st_size - 65536 : 0, seed = 0x9e3779b97f4a7c15ull;
            int reads = 0;
            u64 rb = 0;
            t0 = now_ns();
            for (; buf && span && reads < 256 && now_ns() - t0 < 4000000000ull; reads++) {
                seed = seed * 6364136223846793005ull + 1442695040888963407ull;
                fseeko(f, (off_t)((seed >> 11) % span) & ~(off_t)4095, SEEK_SET);
                rb += fread(buf, 1, 65536, f);
            }
            dt = now_ns() - t0;
            kv("random_read_64k", "lecturas=%d ms=%llu MBps=%.1f iops=%.0f", reads, (unsigned long long)(dt / 1000000ull),
               dt ? (double)rb / (double)MB / ((double)dt / 1e9) : 0.0, dt ? reads / ((double)dt / 1e9) : 0.0);
            free(buf);
            fclose(f);
        }
    }
    out_checkpoint();
    /* >4 GB file on the SD card (exFAT) - a temporary file, never the dump */
    probe_mark("ES_STATVFS");
    struct statvfs vf;
    if (statvfs("sdmc:/", &vf) == 0) {
        u64 freeb = (u64)vf.f_bavail * (u64)vf.f_frsize;
        kv("sd_libre_bytes", "%llu", (unsigned long long)freeb);
        if (freeb < 6ull * 1024 * MB) { kv("archivo_mayor_4GB", "NO_PROBADO (menos de 6 GB libres)"); return; }
    }
    const char *tmp = "sdmc:/probe_4g.tmp";
    probe_mark("ES_4G_OPEN");
    int fd = open(tmp, O_CREAT | O_TRUNC | O_WRONLY, 0644);
    if (fd < 0) { kv("archivo_mayor_4GB", "ERROR open errno=%d", errno); return; }
    kv("archivo_mayor_4GB", "iniciando ftruncate a 4 GiB + 4 KiB");
    out_checkpoint();
    u64 t0 = now_ns();
    probe_mark("ES_4G_FTRUNCATE");
    int r = ftruncate(fd, (off_t)(4ull * 1024 * MB + 4096));
    int e = errno;
    off_t end = lseek(fd, 0, SEEK_END);
    close(fd);
    unlink(tmp);
    kv("archivo_mayor_4GB", "%s ftruncate=%d errno=%d tam=%lld ms=%llu", (r == 0 && end > (off_t)(4ull * 1024 * MB)) ? "SI" : "NO",
       r, r ? e : 0, (long long)end, (unsigned long long)((now_ns() - t0) / 1000000ull));
}

/* ================================================================ 12 red */
static int try_connect(const char *ip, int port, char *res, size_t rs) {
    int s = socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) { snprintf(res, rs, "socket errno=%d", errno); return 0; }
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons((u16)port);
    if (inet_pton(AF_INET, ip, &a.sin_addr) != 1) { close(s); snprintf(res, rs, "ip invalida"); return 0; }
    fcntl(s, F_SETFL, fcntl(s, F_GETFL, 0) | O_NONBLOCK);
    int r = connect(s, (struct sockaddr *)&a, sizeof a);
    int ok = 0;
    if (r == 0) ok = 1;
    else if (errno == EINPROGRESS) {
        fd_set w; FD_ZERO(&w); FD_SET(s, &w);
        struct timeval tv = {2, 0};
        if (select(s + 1, NULL, &w, NULL, &tv) > 0) {
            int err = 0; socklen_t el = sizeof err;
            getsockopt(s, SOL_SOCKET, SO_ERROR, &err, &el);
            ok = err == 0;
            snprintf(res, rs, "so_error=%d", err);
        } else snprintf(res, rs, "timeout 2 s");
    } else snprintf(res, rs, "connect errno=%d", errno);
    if (ok) snprintf(res, rs, "conectado");
    close(s);
    return ok;
}

void blk_red(void) {
    Result rc = socketInitializeDefault();
    kv_rc("socket_init", rc);
    if (R_FAILED(rc)) { summary("red NO rc=0x%x", (unsigned)rc); return; }
    int t = socket(AF_INET, SOCK_STREAM, 0), u = socket(AF_INET, SOCK_DGRAM, 0);
    kv("tcp_socket", "%s", t >= 0 ? "SI" : "NO");
    kv("udp_socket", "%s", u >= 0 ? "SI" : "NO");
    if (t >= 0) close(t);
    if (u >= 0) close(u);
    char ip[80] = "";
    int port = 28771;   /* nxlink's default port */
    if (g_ini.nxlink[0]) {
        snprintf(ip, sizeof ip, "%s", g_ini.nxlink);
        char *c = strchr(ip, ':');
        if (c) { *c = 0; port = atoi(c + 1); }
    } else if (__nxlink_host.s_addr) {
        inet_ntop(AF_INET, &__nxlink_host, ip, sizeof ip);
    }
    kv("nxlink_host_loader", "%s", __nxlink_host.s_addr ? inet_ntoa(__nxlink_host) : "-");
    if (ip[0]) {
        char res[64] = "";
        int ok = try_connect(ip, port, res, sizeof res);
        kv("nxlink_connect", "%s:%d %s %s", ip, port, ok ? "OK" : "FAIL", res);
        summary("TCP/UDP %s/%s nxlink %s", t >= 0 ? "SI" : "NO", u >= 0 ? "SI" : "NO", ok ? "OK" : "FAIL");
    } else {
        kv("nxlink_connect", "NO_PROBADO (sin nxlink= en probe.ini ni host del loader)");
        summary("TCP/UDP %s/%s nxlink sin probar", t >= 0 ? "SI" : "NO", u >= 0 ? "SI" : "NO");
    }
    socketExit();
}

/* ================================================================ 13 tiempo */
void blk_tiempo(void) {
    u64 f = armGetSystemTickFreq();
    kv("tick_freq_hz", "%llu", (unsigned long long)f);
    u64 mind = ~0ull;
    for (int i = 0; i < 100000; i++) {
        u64 a = armGetSystemTick(), b;
        do b = armGetSystemTick(); while (b == a);
        if (b - a < mind) mind = b - a;
    }
    kv("tick_resolucion_ns", "%llu", (unsigned long long)(f ? mind * 1000000000ull / f : 0));
    static const u64 req_us[] = {1000, 5000, 16667};
    for (size_t i = 0; i < 3; i++) {
        u64 worst = 0, sum = 0;
        for (int k = 0; k < 20; k++) {
            u64 t0 = now_ns();
            svcSleepThread((s64)req_us[i] * 1000);
            u64 d = (now_ns() - t0) / 1000ull;
            sum += d;
            if (d > worst) worst = d;
        }
        kv("sleep", "pedido_us=%llu medio_us=%llu peor_us=%llu", (unsigned long long)req_us[i],
           (unsigned long long)(sum / 20), (unsigned long long)worst);
    }
    kv("contador_ciclos", "cntpct_el0=SI (armGetSystemTick) pmccntr_el0=NO_PROBADO (puede abortar en EL0)");
    summary("tick %llu Hz, resolucion %llu ns", (unsigned long long)f,
            (unsigned long long)(f ? mind * 1000000000ull / f : 0));
}

/* ================================================================ 14 pesado */
void blk_pesado(void) {
    /* 14a: large allocations */
    kv("bloque", "RAM_grande estado=iniciando");
    out_checkpoint();
    u64 best = 0;
    for (u64 mb = 1024; mb <= 16384; mb += (mb < 2048 ? 1024 : 512)) {
        int ok = try_alloc(mb * MB, 1);
        kv("malloc_step", "%llu MB %s", (unsigned long long)mb, ok ? "ok" : "FAIL");
        out_checkpoint();
        if (!ok) break;
        best = mb;
    }
    kv("malloc_max_individual_mb", "%llu", (unsigned long long)best);
    /* sum of 64 MiB chunks: is there a per-allocation limit below the total? */
    void *chunks[512];
    int nch = 0;
    while (nch < 512 && (chunks[nch] = malloc(64 * MB)) != NULL) nch++;
    for (int i = 0; i < nch; i++) free(chunks[i]);
    kv("malloc_total_en_trozos_64MB_mb", "%d", nch * 64);
    kv("limite_por_asignacion", "%s", (u64)nch * 64 > best + 512 ? "SI (trozos > individual)" : "NO");
    summary("malloc max individual=%llu MB total=%d MB", (unsigned long long)best, nch * 64);
    out_checkpoint();

    /* 14b: memcpy bandwidth */
    kv("bloque", "memcpy estado=iniciando");
    out_checkpoint();
    size_t sz = 256 * MB;
    u8 *a = malloc(sz), *b = malloc(sz);
    if (a && b) {
        memset(a, 1, sz); memset(b, 2, sz);
        u64 t0 = now_ns();
        for (int i = 0; i < 4; i++) memcpy(b, a, sz);
        u64 dt = now_ns() - t0;
        double mbs = dt ? 4.0 * (double)sz / (double)MB / ((double)dt / 1e9) : 0;
        kv("memcpy_256MB_x4", "ms=%llu MBps=%.0f", (unsigned long long)(dt / 1000000ull), mbs);
        summary("memcpy %.0f MB/s", mbs);
    } else kv("memcpy_256MB_x4", "NO_PROBADO (malloc 2x256 MB fallo)");
    free(a); free(b);
    out_checkpoint();

    /* 14c: JIT through kaiHEN's provider (libounce Jit API) */
    kv("bloque", "JIT estado=iniciando (si la consola se reinicia aqui, JIT no permitido)");
    out_checkpoint();
    Jit j;
    Result rc = jitCreate(&j, 0x1000);
    kv_rc("jit_create", rc);
    if (R_FAILED(rc)) { kv("jit", "NO"); summary("JIT NO jitCreate rc=0x%x", (unsigned)rc); return; }
    kv("jit_type", "%d", (int)j.type);
    u32 *rw = jitGetRwAddr(&j);
    void *rx = jitGetRxAddr(&j);
    kv("jit_rw_distinto_de_rx", "%s (W^X: escritura por alias RW, ejecucion por RX)", (void *)rw != rx ? "SI" : "NO");
    rc = jitTransitionToWritable(&j);
    kv_rc("jit_to_writable", rc);
    rw[0] = 0x52800540u;   /* mov w0, #42 */
    rw[1] = 0xd65f03c0u;   /* ret */
    rc = jitTransitionToExecutable(&j);
    kv_rc("jit_to_executable", rc);
    kv("jit_icache", "invalidacion hecha por libounce en jitTransitionToExecutable");
    out_checkpoint();
    int ret = -1;
    if (R_SUCCEEDED(rc)) {
        int (*fn)(void) = (int (*)(void))rx;
        ret = fn();
    }
    kv("jit_ejecucion", "%s retorno=%d", ret == 42 ? "PASS" : "FAIL", ret);
    jitClose(&j);
    summary("JIT %s (ret=%d)", ret == 42 ? "PASS" : "FAIL", ret);
}
