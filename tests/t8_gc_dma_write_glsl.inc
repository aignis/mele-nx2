R"glsl(#version 460
#extension GL_EXT_buffer_reference : require
#extension GL_EXT_shader_explicit_arithmetic_types_int64 : require
layout(local_size_x=64) in;
layout(buffer_reference, std430, buffer_reference_align=4) buffer PhysicalWord { uint value; };
layout(set=0,binding=0,std430) readonly buffer Flat { uint data[]; } flatbuf;
layout(set=0,binding=1,std430) readonly buffer Bda { uint64_t page[]; } table;
layout(set=0,binding=2,std430) buffer Fault { uint words[]; } faultbuf;
void main() {
    uint index = gl_GlobalInvocationID.x;
    if (index >= flatbuf.data[1]) return;
    uint64_t guest = uint64_t(flatbuf.data[0]) + uint64_t(index)*4ul;
    uint64_t bda = table.page[uint(guest >> 14)];
    if (bda == 0ul) {
        atomicOr(faultbuf.words[uint(guest >> 19)], 1u << uint((guest >> 14) & 31ul));
        return;
    }
    PhysicalWord(bda + (guest & 16383ul)).value = 0xa5c30000u ^ index;
}
)glsl"
