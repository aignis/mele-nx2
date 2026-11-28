// Regression: real SRT interpreter must translate arena offsets, never dereference them.
#include <cassert>
#include "common/assert.h"
#undef ASSERT
#undef UNREACHABLE
#define ASSERT(x) assert(x)
#define UNREACHABLE() std::abort()
#include "shader_recompiler/ir/passes/srt_runtime.h"
static unsigned native_calls;
static void PS4_SYSV_ABI native_walker(const u32*,u32*) { ++native_calls; }
int main() {
 std::array<unsigned char,4096> arena{};
 T8::guest_base=arena.data();T8::guest_size=arena.size();T8::mapped={{0,arena.size()}};
 u64 nested=1024;u32 expected=0x1234abcd;
 std::memcpy(arena.data()+512,&nested,sizeof(nested));
 std::memcpy(arena.data()+1028,&expected,sizeof(expected));
 std::array<u32,16> ud{};ud[0]=512;u32 output=0;
 Shader::PersistentSrtInfo info;
 using Shader::SrtOp;
 info.program={u32(SrtOp::PushPtrUd),0,u32(SrtOp::PushPtrImm),0,u32(SrtOp::CopyImm),1,0,u32(SrtOp::PopPtr),u32(SrtOp::PopPtr),u32(SrtOp::End)};
 info.flattened_bufsize_dw=1;info.walker_func=native_walker;
 Shader::RefreshSrt(info,ud.data(),&output);
 if(output!=expected || native_calls || Shader::SrtSafeRead<u32>(0)!=0 || Shader::SrtSafeRead<u64>(4092)!=0)return 1;
 std::puts("T721_SRT_ARENA_PASS nested_offset=1028 native_calls=0 invalid_reads=zero");
}
