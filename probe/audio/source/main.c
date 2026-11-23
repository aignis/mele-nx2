/* SPDX-License-Identifier: MIT */
#include <switch.h>
#include <fcntl.h>
#include <malloc.h>
#include <math.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define BUFFER_BYTES 0x1000u
#define BUFFER_COUNT 4u
#define FRAMES_PER_BUFFER (BUFFER_BYTES / (2u * sizeof(int16_t)))
#define BUFFER_PLAYS 94u /* 96256 frames, 2.005 seconds at 48 kHz. */

static int logfd = -1;
static int log_line(const char *fmt, ...) {
    char line[256]; va_list ap;
    va_start(ap, fmt); int n = vsnprintf(line, sizeof line, fmt, ap); va_end(ap);
    if (n < 0 || (size_t)n >= sizeof line) return -1;
    return write(logfd, line, (size_t)n) == n && fsync(logfd) == 0 ? 0 : -1;
}

int main(void) {
    AudioOutBuffer buffers[BUFFER_COUNT] = {0};
    Result rc; unsigned played = 0; int initialized = 0, started = 0, ok = 0;
    logfd = open("sdmc:/me1/audio-probe.log", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (logfd < 0) logfd = open("sdmc:/audio-probe.log", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (logfd < 0) return 1;
    if (log_line("AUDIO_PROBE start\n")) goto done;
    rc = audoutInitialize();
    initialized = R_SUCCEEDED(rc);
    if (log_line("audoutInitialize rc=0x%08x\n", rc) || !initialized) goto done;
    u32 rate = audoutGetSampleRate(), channels = audoutGetChannelCount();
    PcmFormat format = audoutGetPcmFormat();
    if (log_line("format rate=%u channels=%u pcm=%u\n", rate, channels, (unsigned)format)) goto done;
    if (rate != 48000 || channels != 2 || format != PcmFormat_Int16) {
        (void)log_line("unsupported_format\n"); goto done;
    }
    for (unsigned i = 0; i < BUFFER_COUNT; ++i) {
        buffers[i].buffer = memalign(BUFFER_BYTES, BUFFER_BYTES);
        if (log_line("allocate index=%u success=%d\n", i, buffers[i].buffer != NULL) || !buffers[i].buffer) goto done;
        buffers[i].buffer_size = BUFFER_BYTES;
        buffers[i].data_size = BUFFER_BYTES;
    }
    rc = audoutStartAudioOut();
    started = R_SUCCEEDED(rc);
    if (log_line("audoutStartAudioOut rc=0x%08x\n", rc) || !started) goto done;
    for (unsigned i = 0; i < BUFFER_PLAYS; ++i) {
        AudioOutBuffer *buf = &buffers[i % BUFFER_COUNT];
        int16_t *samples = buf->buffer;
        for (unsigned f = 0; f < FRAMES_PER_BUFFER; ++f) {
            double t = (double)(i * FRAMES_PER_BUFFER + f) / 48000.0;
            int16_t sample = (int16_t)(8000.0 * sin(2.0 * 3.14159265358979323846 * 440.0 * t));
            samples[f * 2] = sample; samples[f * 2 + 1] = sample;
        }
        rc = audoutAppendAudioOutBuffer(buf);
        if (log_line("append n=%u buffer=%u rc=0x%08x\n", i, i % BUFFER_COUNT, rc) || R_FAILED(rc)) goto done;
        AudioOutBuffer *released = NULL; u32 count = 0;
        rc = audoutWaitPlayFinish(&released, &count, 5000000000ULL);
        if (R_SUCCEEDED(rc) && released == buf && count == 1) ++played;
        if (log_line("wait n=%u rc=0x%08x released=%u expected=%d played=%u\n", i, rc, count, released == buf, played) || R_FAILED(rc) || released != buf || count != 1) goto done;
    }
    ok = 1;
done:
    if (started) { rc = audoutStopAudioOut(); (void)log_line("audoutStopAudioOut rc=0x%08x\n", rc); if (R_FAILED(rc)) ok = 0; }
    if (initialized) { audoutExit(); (void)log_line("audoutExit\n"); }
    for (unsigned i = 0; i < BUFFER_COUNT; ++i) free(buffers[i].buffer);
    (void)log_line("AUDIO_PROBE %s played=%u\n", ok ? "PASS" : "FAIL", played);
    if (close(logfd) != 0) ok = 0;
    return ok ? 0 : 1;
}
