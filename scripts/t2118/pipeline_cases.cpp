// Real-pass fixture; execution awaits the accredited host link recipe.
#include <array>
#include <bit>
#include <cstdio>
#include <cstdlib>
#include "shader_recompiler/frontend/control_flow_graph.h"
#include "shader_recompiler/ir/passes/ir_passes.h"
#include "shader_recompiler/ir/srt_gvn_table.h"
#include "shader_recompiler/profile.h"
using namespace Shader;
static unsigned checks;
struct Read {u64 address,size;bool operator==(const Read&) const=default;};
static std::vector<Read> trace;
void T2118ObserveRead(u64 a,u64 n){trace.push_back({a,n});}
static void Check(bool ok){++checks;if(!ok){std::fprintf(stderr,"FAIL pipeline check=%u\n",checks);std::abort();}}
static void Pipeline(bool extended,bool unknown){
 trace.clear();std::printf("PIPELINE extended=%d unknown=%d\n",extended,unknown);std::fflush(stdout);
 Common::ObjectPool<IR::Inst> pool(128);IR::Block block(pool);Gcn::Block cfg{};block.cfg_block=&cfg;
 Info info{};IR::Program program(info);program.blocks.push_back(&block);program.post_order_blocks.push_back(&block);Profile profile{};
 std::array<u32,16> ud{};std::array<u32,128> arena{};T8::guest_base=reinterpret_cast<unsigned char*>(arena.data());T8::guest_size=sizeof(arena);T8::mapped={{0x100,0x140}};
 AmdGpu::Buffer sharp{};sharp.base_address=0x300;sharp.num_records=16;auto raw=std::bit_cast<std::array<u32,4>>(sharp);
 auto make=[&](IR::Opcode op,std::initializer_list<IR::Value> args){return &*block.PrependNewInst(block.end(),op,args);};
 auto ud_inst=[&](u32 r){return make(IR::Opcode::GetUserData,{IR::Value(IR::ScalarReg(r))});};
 std::array<IR::Value,4> words{};
 if(extended){ud[0]=0x100;std::copy(raw.begin(),raw.end(),arena.begin()+0x100/4);auto* ptr=make(IR::Opcode::CompositeConstructU32x2,{IR::Value(ud_inst(0)),IR::Value(ud_inst(1))});for(u32 i=0;i<4;i++)words[i]=IR::Value(make(IR::Opcode::ReadConst,{IR::Value(ptr),IR::Value(i)}));}
 else {for(u32 i=0;i<4;i++){ud[i+2]=raw[i];words[i]=IR::Value(ud_inst(i+2));}}
 auto* alias=make(IR::Opcode::Identity,{words[0]});words[0]=IR::Value(alias);
 Optimization::SrtGvnTable gvn;Check(gvn.GetValueNumber(words[0])==gvn.GetValueNumber(words[0].Resolve()));
 Check(words[0].TryInst()==alias && words[0].Resolve().TryInst()!=alias);
 auto* constant=make(IR::Opcode::Identity,{IR::Value(u32(9))});Check(IR::Value(constant).TryInst()==constant && IR::Value(constant).Resolve().TryInst()==nullptr);
 if(unknown){auto* phi=pool.Create(IR::Opcode::Phi,static_cast<u32>(IR::Type::U32));phi->SetParent(&block);block.Instructions().push_back(*phi);phi->AddPhiOperand(&block,IR::Value(phi));words[0]=IR::Value(phi);}
 auto* handle=make(IR::Opcode::CompositeConstructU32x4,{words[0],words[1],words[2],words[3]});auto* load=make(IR::Opcode::ReadConstBuffer,{IR::Value(handle),IR::Value(u32(0))});info.user_data=ud;
 auto resources=Optimization::ResourceDiscoverPass(program,profile);Check(!resources.empty());Optimization::FlattenExtendedUserdataPass(program);Optimization::ResourcePatchingPass(info,resources,profile);
 Check(load->Arg(0).IsImmediate() && info.buffers.size()>=1);
 auto result=info.buffers[load->Arg(0).U32()].GetSharp(info);
 if(unknown)Check(result==AmdGpu::Buffer::Null());else Check(result==sharp);
 if(extended)Check(trace==std::vector<Read>{{0x100,4},{0x104,4},{0x108,4},{0x10c,4}});else Check(trace.empty());
 if(extended&&!unknown){auto first=info.flattened_ud_buf;trace.clear();arena[0x100/4]=0x380;info.RefreshFlatBuf();Check(info.buffers[load->Arg(0).U32()].GetSharp(info).base_address==0x380);Check(first!=info.flattened_ud_buf);Check(trace==std::vector<Read>{{0x100,4},{0x104,4},{0x108,4},{0x10c,4}});}
 for(auto& inst:block)inst.ClearArgs();
}
int main(){Pipeline(false,false);Pipeline(true,false);Pipeline(false,true);std::puts("REAL_DISCOVER_FLATTEN_PATCHING_PASS");}
