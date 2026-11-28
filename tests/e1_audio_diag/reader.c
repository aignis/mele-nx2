#define _POSIX_C_SOURCE 200809L
#include "lift_audio_diag.h"
#include <assert.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    AudioDiagReader *reader;
    uint64_t now_ms, batch;
    unsigned lines, ports, injected, reentrant, expected_records;
} Context;

static void consume(void *opaque, const char *line) {
    Context *c = opaque;
    char expected[80];
    assert(strlen(line) < AUDIO_DIAG_LINE_BYTES);
    snprintf(expected, sizeof expected, "schema=1 batch=%" PRIu64 " ms=%" PRIu64,
             c->batch, c->now_ms);
    assert(strstr(line, expected));
    if (!strncmp(line,"LIFT_AUDIO_STATS ",17) || !strncmp(line,"LIFT_AUDIO_IMPORTS ",19) || !strncmp(line,"LIFT_AUDIO_PORT ",16) || !strncmp(line,"LIFT_AUDIO3D ",13)) ++c->lines;
    if (!strncmp(line, "LIFT_AUDIO_STATS", 16)) {
        const char *field = strstr(line, " records=");
        assert(field && sscanf(field, " records=%u", &c->expected_records) == 1);
    }
    if (!strncmp(line, "LIFT_AUDIO_PORT", 15)) {
        const char *field = strstr(line, " slot=");
        unsigned slot = AUDIO_DIAG_PORTS;
        assert(field && sscanf(field, " slot=%u", &slot) == 1);
        assert(slot < AUDIO_DIAG_PORTS);
        c->ports |= 1u << slot;
    }
    if (!c->injected) {
        c->injected = 1;
        /* Producer writes never acquire the consumer gate; this change must
         * appear in the NEXT snapshot, not midway through this batch. */
        lift_audio_diag_add(1, AD_OUTPUT, 1);
        AudioDiagSnapshot snap;
        lift_audio_diag_snapshot(&snap);
        assert(snap.port[1].count[AD_OUTPUT] != 0);
        assert(lift_audio_diag_poll(c->reader, c->now_ms + 1000, consume, c) == 0);
        ++c->reentrant;
    }
}

typedef struct { Context *context; pthread_barrier_t *start; int result; } Call;
static void *poll_thread(void *opaque) {
    Call *c = opaque;
    pthread_barrier_wait(c->start);
    c->result = lift_audio_diag_poll(c->context->reader, 0, consume, c->context);
    return NULL;
}

int main(void) {
    AudioDiagReader reader = {0};
    Context c = {.reader = &reader, .batch = 1};
    lift_audio_diag_open(0, 4, 48000, 256, 1);
    lift_audio_diag_3d("sceAudio3dPortPush");
    assert(lift_audio_diag_poll(NULL, 0, consume, &c) == -1);
    assert(lift_audio_diag_poll(&reader, 0, NULL, &c) == -1);
    assert(reader.started == 0);
    assert(lift_audio_diag_poll(&reader, 0, consume, &c) == 1);
    assert(c.lines == 4 && c.expected_records == 4 && c.ports == 1u && c.reentrant == 1);
    assert(lift_audio_diag_poll(&reader, 0, consume, &c) == 0);
    assert(lift_audio_diag_poll(&reader, 999, consume, &c) == 0);
    c.now_ms = 1000; c.batch = 2; c.ports = 0;
    assert(lift_audio_diag_poll(&reader, c.now_ms, consume, &c) == 1);
    assert(c.ports == 3u);
    assert(lift_audio_diag_poll(&reader, 12, consume, &c) == 0);
    c.now_ms = 100000; c.batch = 3;
    assert(lift_audio_diag_poll(&reader, c.now_ms, consume, &c) == 1);
    assert(lift_audio_diag_poll(&reader, c.now_ms, consume, &c) == 0);
    assert(reader.batch == 3); /* no catch-up burst */

    AudioDiagReader independent = {0};
    Context other = {.reader = &independent, .batch = 1};
    assert(lift_audio_diag_poll(&independent, 0, consume, &other) == 1);
    assert(independent.batch == 1 && reader.batch == 3);

    AudioDiagReader shared = {0};
    Context concurrent = {.reader = &shared, .batch = 1};
    pthread_barrier_t start;
    assert(!pthread_barrier_init(&start, NULL, 3));
    Call calls[2] = {{.context = &concurrent, .start = &start},
                     {.context = &concurrent, .start = &start}};
    pthread_t threads[2];
    for (unsigned i = 0; i < 2; ++i)
        assert(!pthread_create(&threads[i], NULL, poll_thread, &calls[i]));
    pthread_barrier_wait(&start);
    for (unsigned i = 0; i < 2; ++i) assert(!pthread_join(threads[i], NULL));
    assert(!pthread_barrier_destroy(&start));
    assert(calls[0].result + calls[1].result == 1);
    assert(shared.batch == 1 && concurrent.lines == 5 && concurrent.expected_records == 5);
    puts("AUDIO_DIAG_READER_BATCH_CADENCE_REENTRANCY_CONCURRENCY_PASS");
    return 0;
}
