// SPDX-License-Identifier: GPL-3.0-or-later
#include "common/serdes.h"
#include "shader_recompiler/ir/passes/srt.h"
#include <cstdio>
#include <stdexcept>
int main() {
    Serialization::Archive archive;
    {
        Shader::PersistentSrtInfo source;
        source.flattened_bufsize_dw = 37;
        source.program = {1, 3, 5, 7, 9};
        source.Serialize(archive);
    }
    auto bytes = archive.TakeOff();
    for (int i = 0; i < 100; ++i) {
        Shader::PersistentSrtInfo target;
        for (int reuse = 0; reuse < 2; ++reuse) {
            target.program.clear();
            Serialization::Archive input{std::vector<u8>(bytes)};
            if (!target.Deserialize(input) || target.flattened_bufsize_dw != 37 ||
                target.program != std::vector<u32>{1,3,5,7,9} ||
                target.walker_func || target.walker_func_size)
                throw std::runtime_error("SRT lifecycle roundtrip failed");
        }
    }
    std::puts("SRT explicit roundtrip destruction/reuse PASS");
}
