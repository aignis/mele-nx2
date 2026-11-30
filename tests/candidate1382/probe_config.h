// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdio>
#include <mutex>
namespace Probe1382 {
inline bool requested{}, cfg_valid{}, frozen{};
inline std::once_flag freeze_once;
inline bool Parse(FILE* f, bool& valid) {
    valid = false;
    if (!f) return false;
    const int v = std::fgetc(f), newline = std::fgetc(f), end = std::fgetc(f);
    valid = (v == '0' || v == '1') && newline == '\n' && end == EOF && !std::ferror(f);
    return valid && v == '1';
}
inline void Freeze(const char* path) {
    std::call_once(freeze_once, [=] {
        FILE* f = std::fopen(path, "rb");
        requested = Parse(f, cfg_valid);
        if (f && std::fclose(f)) { cfg_valid = false; requested = false; }
        frozen = true;
    });
}
}
