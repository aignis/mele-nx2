/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifdef LIFT_PC_SAMPLER

#include "lift_pc_sampler.h"
#include "lift_session.h"
#include "lift_2c0.h"

#ifdef __SWITCH__
#include <switch.h>
#endif
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

enum {
    LIFT_PC_SAMPLE_CAP = 32768u,
    LIFT_PC_PERIOD_NS = 4000000ll, /* 250 Hz */
    LIFT_PC_MAX_CONSEC_FAILS = 3u
};

extern void lift_threads_get_os_handles(uint32_t *main_handle, uint32_t *slot21_handle) __attribute__((weak));

static LiftPcSampleRecord g_pc_samples[LIFT_PC_SAMPLE_CAP];
static uint32_t g_pc_sample_count;
static uint32_t g_pc_started;
static uint32_t g_pc_stopped;
static uint32_t g_pc_stop_req;
static uint32_t g_pc_auto_off;
static uint32_t g_pc_thread_created;
static uint64_t g_pc_start_ns;
#ifdef __SWITCH__
static Thread g_pc_thread;
#endif

static int lift_pc_write_all(int fd, const void *buf, size_t len) {
    const uint8_t *p = (const uint8_t *)buf;
    while (len > 0u) {
        ssize_t n = write(fd, p, len);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        if (n == 0) return -1;
        p += (size_t)n;
        len -= (size_t)n;
    }
    return 0;
}

#ifdef __SWITCH__
/* Sample one target thread OS handle safely using Pause -> GetContext3 -> Runnable. */
static int lift_pc_sample_one(uint32_t h, int32_t slot, uint64_t now_ns) {
    Result rc = svcSetThreadActivity((Handle)h, ThreadActivity_Paused);
    if (R_FAILED(rc)) return -1;

    ThreadContext ctx;
    memset(&ctx, 0, sizeof(ctx));
    rc = svcGetThreadContext3(&ctx, (Handle)h);
    (void)svcSetThreadActivity((Handle)h, ThreadActivity_Runnable);
    if (R_FAILED(rc)) return -1;

    uint32_t idx = g_pc_sample_count;
    if (idx < LIFT_PC_SAMPLE_CAP) {
        g_pc_samples[idx].ts_ns = (now_ns >= g_pc_start_ns) ? (now_ns - g_pc_start_ns) : 0u;
        g_pc_samples[idx].pc = ctx.pc.x;
        g_pc_samples[idx].slot = slot;
        g_pc_samples[idx].flags = ctx.psr;
        g_pc_sample_count = idx + 1u;
    }
    return 0;
}

static void lift_pc_sampler_thread_fn(void *arg) {
    (void)arg;
#ifdef LIFT_T73_SIX_CORE
    lift_2c0_bind_role(LIFT_2C0_AUX);
#else
    (void)svcSetThreadCoreMask(CUR_THREAD_HANDLE, 5, 1ULL << 5);
#endif
    static const int32_t slots[2] = {-1, 21};
    uint32_t slot_fails[2] = {0u, 0u};
    uint8_t slot_disabled[2] = {0u, 0u};
    uint32_t consec_fails = 0u;

    while (!__atomic_load_n(&g_pc_stop_req, __ATOMIC_ACQUIRE) &&
           g_pc_sample_count < LIFT_PC_SAMPLE_CAP) {
        uint32_t handles[2] = {0u, 0u};
        if (lift_threads_get_os_handles) {
            lift_threads_get_os_handles(&handles[0], &handles[1]);
        }
        uint64_t now_ns = armTicksToNs(armGetSystemTick());
        int tick_ok = 0;
        int tick_fail = 0;

        for (unsigned i = 0; i < 2u; i++) {
            if (slot_disabled[i] || !handles[i]) continue;
            if (g_pc_sample_count >= LIFT_PC_SAMPLE_CAP) break;
            if (lift_pc_sample_one(handles[i], slots[i], now_ns) == 0) {
                slot_fails[i] = 0u;
                tick_ok = 1;
            } else {
                slot_fails[i]++;
                tick_fail = 1;
                if (slot_fails[i] >= LIFT_PC_MAX_CONSEC_FAILS) {
                    slot_disabled[i] = 1u;
                }
            }
        }

        if (tick_ok) {
            consec_fails = 0u;
        } else if (tick_fail) {
            consec_fails++;
            if (consec_fails >= LIFT_PC_MAX_CONSEC_FAILS ||
                (slot_disabled[0] && slot_disabled[1])) {
                __atomic_store_n(&g_pc_auto_off, 1u, __ATOMIC_RELEASE);
                break;
            }
        }

        svcSleepThread(LIFT_PC_PERIOD_NS);
    }
}
#endif /* __SWITCH__ */

/* Start core-5 PC sampler thread once tramo=1 begins (idempotent). */
void lift_pc_sampler_start(void) {
    if (__atomic_exchange_n(&g_pc_started, 1u, __ATOMIC_ACQ_REL)) return;
    __atomic_store_n(&g_pc_stop_req, 0u, __ATOMIC_RELEASE);
    __atomic_store_n(&g_pc_auto_off, 0u, __ATOMIC_RELEASE);
    g_pc_sample_count = 0u;
#ifdef __SWITCH__
    g_pc_start_ns = armTicksToNs(armGetSystemTick());
    Result rc = threadCreate(&g_pc_thread, lift_pc_sampler_thread_fn, NULL, NULL,
                             0x10000, 0x30, 5);
    if (R_FAILED(rc)) {
        rc = threadCreate(&g_pc_thread, lift_pc_sampler_thread_fn, NULL, NULL,
                          0x10000, 0x30, -2);
    }
    if (R_SUCCEEDED(rc) && R_SUCCEEDED(threadStart(&g_pc_thread))) {
        __atomic_store_n(&g_pc_thread_created, 1u, __ATOMIC_RELEASE);
    } else {
        if (R_SUCCEEDED(rc)) (void)threadClose(&g_pc_thread);
        __atomic_store_n(&g_pc_auto_off, 1u, __ATOMIC_RELEASE);
    }
#endif
}

/* Stop PC sampler thread before guest handles teardown and dump pc-samples.bin. */
void lift_pc_sampler_stop(void) {
    if (__atomic_exchange_n(&g_pc_stopped, 1u, __ATOMIC_ACQ_REL)) return;
    if (!__atomic_load_n(&g_pc_started, __ATOMIC_ACQUIRE)) return;

    __atomic_store_n(&g_pc_stop_req, 1u, __ATOMIC_RELEASE);
#ifdef __SWITCH__
    if (__atomic_load_n(&g_pc_thread_created, __ATOMIC_ACQUIRE)) {
        (void)threadWaitForExit(&g_pc_thread);
        (void)threadClose(&g_pc_thread);
        __atomic_store_n(&g_pc_thread_created, 0u, __ATOMIC_RELEASE);
    }
#endif

    uint32_t count = g_pc_sample_count;
    if (count > LIFT_PC_SAMPLE_CAP) count = LIFT_PC_SAMPLE_CAP;
    uint32_t auto_off = __atomic_load_n(&g_pc_auto_off, __ATOMIC_ACQUIRE);

    LiftPcSampleHeader hdr;
    hdr.magic[0] = 'M';
    hdr.magic[1] = 'E';
    hdr.magic[2] = '1';
    hdr.magic[3] = 'P';
    hdr.version = 1u;
    hdr.record_size = (uint32_t)sizeof(LiftPcSampleRecord);
    hdr.flags = auto_off ? 1u : 0u;
    hdr.anchor_addr = (uint64_t)(uintptr_t)&lift_session_start;
    hdr.sample_count = (uint64_t)count;

    int write_ok = 0;
    char path[512];
    if (lift_session_path(path, sizeof path, "pc-samples.bin")) {
        int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
        if (fd >= 0) {
            int ok = (lift_pc_write_all(fd, &hdr, sizeof(hdr)) == 0);
            if (ok && count > 0u) {
                ok = (lift_pc_write_all(fd, g_pc_samples,
                                        (size_t)count * sizeof(LiftPcSampleRecord)) == 0);
            }
            if (ok && fsync(fd) != 0) ok = 0;
            if (close(fd) != 0) ok = 0;
            write_ok = ok;
        }
    }

    char line[192];
    snprintf(line, sizeof(line),
             "PC_SAMPLER samples=%u auto_off=%u anchor=0x%llx ok=%d",
             (unsigned)count, (unsigned)auto_off,
             (unsigned long long)hdr.anchor_addr, write_ok);
    lift_session_log_line(line);
}

#endif /* LIFT_PC_SAMPLER */
