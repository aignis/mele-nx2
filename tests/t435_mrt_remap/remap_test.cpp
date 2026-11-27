#include <array>
#include <cstdint>
#include <cassert>
using u8=uint8_t;using u32=uint32_t;
struct Mask { u32 bits; u32 GetMask(u32 i)const{return (bits>>(4*i))&15;} };
struct Regs { Mask color_shader_mask,color_target_mask; std::array<bool,8> color_buffers; };
// Compact export slots only when CB_SHADER_MASK contains a hole.
template <typename Registers>
std::array<u8, 8> BuildMrtRemap(const Registers& regs) {
    std::array<u8, 8> map{0, 1, 2, 3, 4, 5, 6, 7};
    bool gap = false, sparse = false;
    for (u32 cb = 0; cb < 8; ++cb) {
        if (regs.color_shader_mask.GetMask(cb)) sparse |= gap;
        else gap = true;
    }
    if (!sparse) return map;
    map.fill(8); // Unbound exports must not alias a live attachment.
    u32 slot = 0;
    for (u32 cb = 0; cb < 8; ++cb) {
        if (regs.color_shader_mask.GetMask(cb))
            map[slot++] = cb;
    }
    return map;
}

int main(){
Regs r{{0xf0f},{0xfff},{true,true,true,true,true,true,true,true}};
auto m=BuildMrtRemap(r);assert(m[0]==0&&m[1]==2&&m[2]==8);
r.color_shader_mask.bits=0xff; m=BuildMrtRemap(r);for(unsigned i=0;i<8;i++)assert(m[i]==i);
r.color_shader_mask.bits=0xf0f;r.color_buffers[2]=false;m=BuildMrtRemap(r);assert(m[0]==0&&m[1]==2);
r.color_shader_mask.bits=0xf0f0; r.color_buffers[1]=false; r.color_target_mask.bits=0xf000; m=BuildMrtRemap(r); assert(m[0]==1&&m[1]==3&&m[2]==8);
r.color_shader_mask.bits=0xf0f; r.color_buffers[2]=true;r.color_target_mask.bits=0xf;m=BuildMrtRemap(r);assert(m[0]==0&&m[1]==2);
}
