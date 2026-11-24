/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_AUDIO_DIAG_H
#define LIFT_AUDIO_DIAG_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
#define AUDIO_DIAG_PORTS 17u /* 16 HLE slots plus invalid/unattributed */
#define AUDIO_DIAG_OTHER 16u
#define AUDIO_DIAG_3D 12u
/* Cumulative independent atomic fields: snapshot is approximate across writers. */
enum AudioDiagCounter { AD_OPEN, AD_OPEN_FALLBACK, AD_OUTPUT, AD_OUTPUTS, AD_DRAIN,
 AD_OFFERED, AD_ACCEPTED, AD_DROP_FORMAT, AD_DROP_FREQ, AD_DROP_LEN, AD_DROP_PTR,
 AD_DROP_BACKEND, AD_ERRORS, AD_BLOCKS, AD_INPUT_NONZERO, AD_CONVERTED_NONZERO, AD_COUNT };
enum AudioDiagBackend { AB_UNDERRUN, AB_REBUFFER, AB_RESUME, AB_POP_FRAMES,
 AB_ZERO_FRAMES, AB_INITIAL_ZERO_FRAMES, AB_APPEND, AB_APPEND_NONZERO, AB_RELEASE,
 AB_ERRORS, AB_COUNT };
typedef struct { uint64_t count[AD_COUNT]; uint32_t format, frequency, frames; } AudioDiagPort;
typedef struct { AudioDiagPort port[AUDIO_DIAG_PORTS]; uint64_t backend[AB_COUNT];
 uint64_t audio3d[AUDIO_DIAG_3D]; uint32_t state, last_error, last_error_site; } AudioDiagSnapshot;
void lift_audio_diag_add(unsigned port, enum AudioDiagCounter key, uint64_t n);
void lift_audio_diag_open(unsigned port,unsigned format,unsigned frequency,unsigned frames,int ready);
void lift_audio_diag_backend(enum AudioDiagBackend key,uint64_t n);
void lift_audio_diag_state(int state);
void lift_audio_diag_error(unsigned site,uint32_t rc);
void lift_audio_diag_3d(const char *name);
void lift_audio_diag_block(unsigned port,const void *input,unsigned frames,unsigned format,const int16_t *converted);
void lift_audio_diag_snapshot(AudioDiagSnapshot *out);
/* Reader owns pacing. At most one snapshot per second, no allocation; callback outside all audio locks.
 * First call emits immediately. Repeated/backward timestamps do not emit. */
typedef void (*AudioDiagSink)(void *context,const char *line);
void lift_audio_diag_emit(uint64_t now_ms,AudioDiagSink sink,void *context);
#ifdef __cplusplus
}
#endif
#endif
