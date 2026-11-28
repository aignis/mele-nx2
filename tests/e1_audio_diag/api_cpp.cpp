#include "lift_audio_diag.h"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <type_traits>
static_assert(std::is_standard_layout<AudioDiagReader>::value, "C reader layout");
struct SinkContext { const char *identity; char last[AUDIO_DIAG_LINE_BYTES]; unsigned lines; };
static void existing_sink_adapter(void *opaque, const char *line) noexcept {
    auto &c = *static_cast<SinkContext *>(opaque);
    assert(std::strcmp(c.identity, "shared-build/shared-session") == 0);
    const auto size = std::strlen(line);
    assert(size < sizeof c.last);
    std::memcpy(c.last, line, size + 1); // copy before returning: input is transient
    if (!std::strncmp(line,"LIFT_AUDIO_STATS ",17) || !std::strncmp(line,"LIFT_AUDIO_IMPORTS ",19)) ++c.lines;
}
int main() {
    AudioDiagReader reader{};
    SinkContext ctx{"shared-build/shared-session", {}, 0};
    assert(lift_audio_diag_poll(&reader, 7, existing_sink_adapter, &ctx) == 1);
    assert(ctx.lines == 2 && std::strstr(ctx.last, "schema=1 batch=1 ms=7"));
    assert(lift_audio_diag_poll(&reader, 7, existing_sink_adapter, &ctx) == 0);
    assert(lift_audio_diag_poll(&reader, 1007, existing_sink_adapter, &ctx) == 1);
    assert(ctx.lines == 4 && std::strstr(ctx.last, "schema=1 batch=2 ms=1007"));
    std::puts("AUDIO_DIAG_C_CPP_READER_SINK_ABI_PASS");
}
