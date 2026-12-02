// Mapped-runtime cases adapted from existing gcn_srt_reads and T2107 boundary.
#include <array>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include "common/types.h"
struct Read {u64 address,size;bool operator==(const Read&) const=default;};
static std::vector<Read> trace;
static void Observe(u64 a,u64 n){trace.push_back({a,n});}
#define T2118_SRT_OBSERVER(a,n) Observe(a,n)
#include "shader_recompiler/ir/passes/srt_runtime.h"
using namespace Shader;
static unsigned checks;
static void Check(bool ok){if(!ok)std::abort();++checks;}
constexpr u32 op(SrtOp x){return static_cast<u32>(x);}
std::vector<u32> Program(std::initializer_list<u32> x){std::vector<u32> p{SRT_PROGRAM_MAGIC,SRT_PROGRAM_VERSION};p.insert(p.end(),x);return p;}
int main(){
 std::array<u32,1024> arena{};T8::guest_base=reinterpret_cast<unsigned char*>(arena.data());T8::guest_size=sizeof(arena);T8::mapped={{0x100,0x400}};
 std::array<u32,16> ud{};ud[0]=0x100;std::array<u32,64> flat{};
 arena[0x108/4]=0x200;arena[0x204/4]=0x12345678;
 auto p=Program({op(SrtOp::PushPtrUd),0,op(SrtOp::PushPtrImm),2,op(SrtOp::Imm),1,op(SrtOp::CopyDyn),32,op(SrtOp::PopPtr),op(SrtOp::PopPtr),op(SrtOp::End)});
 Check(ValidateSrtProgram(p,flat.size()));RunSrtProgram(p,ud.data(),flat.data(),flat.size());Check(flat[32]==0x12345678);Check(trace==std::vector<Read>{{0x108,8},{0x204,4}});
 auto first=flat;auto owned_program=p;arena[0x204/4]=9;trace.clear();RunSrtProgram(owned_program,ud.data(),flat.data(),flat.size());Check(flat[32]==9 && first[32]==0x12345678);Check(trace==std::vector<Read>{{0x108,8},{0x204,4}});
 struct Binary {SrtOp op;u32 a,b,result;};
 const Binary cases[]={{SrtOp::Add,0xffffffff,3,2},{SrtOp::Sub,5,3,2},{SrtOp::Mul,2,3,6},{SrtOp::Shl,1,33,2},{SrtOp::Shr,8,34,2},{SrtOp::And,7,2,2},{SrtOp::Or,2,4,6},{SrtOp::Xor,7,5,2},{SrtOp::UMin,0xffffffff,2,2},{SrtOp::UMax,2,6,6}};
 for(auto c:cases){auto q=Program({op(SrtOp::PushPtrUd),0,op(SrtOp::Imm),c.a,op(SrtOp::Imm),c.b,op(c.op),op(SrtOp::CopyDyn),32,op(SrtOp::PopPtr),op(SrtOp::End)});arena[(0x100+4*c.result)/4]=17;Check(ValidateSrtProgram(q,flat.size()));RunSrtProgram(q,ud.data(),flat.data(),flat.size());Check(flat[32]==17);}
 auto bad=p;bad[1]=1;flat.fill(0xdeadbeef);auto prior=flat;RunSrtProgram(bad,ud.data(),flat.data(),flat.size());Check(flat==prior && !ValidateSrtProgram(bad,flat.size()));
 for(auto q:{Program({op(SrtOp::PopPtr),op(SrtOp::End)}),Program({op(SrtOp::Imm)}),Program({op(SrtOp::LoadFlat),64,op(SrtOp::End)}),Program({op(SrtOp::PushPtrUd),15,op(SrtOp::End)}),Program({op(SrtOp::Imm),1,op(SrtOp::CopyDyn),64,op(SrtOp::End)})}){Check(!ValidateSrtProgram(q,64));RunSrtProgram(q,ud.data(),flat.data(),64);Check(flat==prior);}
 Check(SrtSafeRead<u32>(0x400)==0 && SrtSafeRead<u64>(0x3fc)==0 && SrtSafeRead<u32>(~u64(0)-1)==0);
 std::printf("CANDIDATE_MAPPED_RUNTIME_PASS checks=%u scope=NO_PIPELINE_NO_TICKET_PROOF\n",checks);
}
