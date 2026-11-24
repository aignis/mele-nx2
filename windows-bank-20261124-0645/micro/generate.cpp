#include <fstream>
#include <iostream>
#include "common/object_pool.h"
#include "shader_recompiler/ir/ir_emitter.h"
#include "shader_recompiler/ir/passes/ir_passes.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"
using namespace Shader;
int main(int argc,char**argv){
 const u32 sentinel=argc>2?u32(std::stoul(argv[2],nullptr,0)):0x5a5a5a5au;
 Info info{}; info.hw_stage=HwStage::Compute;info.sw_stage=SwStage::Compute;
 BufferResource buf{};buf.used_types=IR::Type::U32;buf.is_written=true;
 AmdGpu::Buffer sharp{};sharp.base_address=0x10000;sharp.num_records=8192;sharp.stride=0;
 buf.sharp_fetch.load_mask=0;std::memcpy(buf.sharp_fetch.immediates.data(),&sharp,16);info.buffers.push_back(buf);
 RuntimeInfo rt{};rt.Initialize(HwStage::Compute,SwStage::Compute);rt.hw.cs.workgroup_size={64,1,1};
 Profile profile{};profile.subgroup_size=32;profile.supported_spirv=0x10600;profile.max_shared_memory_size=32768;
 Common::ObjectPool<IR::Inst> pool;IR::Block block(pool);IR::Program program(info);program.blocks={&block};program.post_order_blocks={&block};
 program.syntax_list.push_back({.data={.block=&block},.type=IR::AbstractSyntaxNode::Type::Block});program.syntax_list.push_back({.type=IR::AbstractSyntaxNode::Type::Return});
 IR::IREmitter ir(block);auto lane=ir.GetAttributeU32(IR::Attribute::LocalInvocationIndex);
 auto val=IR::U32{ir.LoadBufferU32(1,ir.Imm32(0),lane,{})};auto bit=ir.IGreaterThan(val,ir.Imm32(0),true);
 auto any=(argc>1 && std::string(argv[1])=="wave")?ir.WaveAny(bit):ir.WorkgroupAny(bit);
 ir.StoreBufferU32(1,ir.Imm32(0),ir.IAdd(lane,ir.Imm32(128)),ir.Select(any,ir.Imm32(1),ir.Imm32(0)),{});
 auto readval=IR::U32{ir.LoadBufferU32(1,ir.Imm32(0),ir.IAdd(lane,ir.Imm32(512)),{})};auto from40=ir.ReadLane(readval,ir.Imm32(40));ir.StoreBufferU32(1,ir.Imm32(0),ir.IAdd(lane,ir.Imm32(448)),from40,{});
 std::ofstream("before.ir")<<IR::DumpBlock(block);
 Optimization::LowerWaveOpsPass(program,rt,profile);
 std::ofstream("lowered.ir")<<IR::DumpBlock(block);
 // Instrumentation is added AFTER the real pass. No replacement for its address/reduction code.
 if(info.shared_memory_scratch_size!=8)throw std::runtime_error("unexpected scratch allocation");
 IR::IREmitter init(block,block.begin());auto init_lane=init.GetAttributeU32(IR::Attribute::LocalInvocationIndex);
 init.PredicatedBegin(init.ILessThan(init_lane,init.Imm32(2),false));init.WriteShared(32,init.Imm32(sentinel),init.ShiftLeftLogical(init_lane,init.Imm32(2)));init.PredicatedEnd();init.LdsBarrier();
 std::vector<IR::Inst*> writes;IR::Inst* first_barrier=nullptr;bool seen=false;
 for(auto& inst:block){if(inst.GetOpcode()==IR::Opcode::WriteSharedU32 && inst.Arg(1)!=init.Imm32(sentinel)){if(!seen){writes.push_back(&inst);seen=true;}}else if(seen && !first_barrier && inst.GetOpcode()==IR::Opcode::LdsBarrier)first_barrier=&inst;}
 std::cerr<<"publication writes="<<writes.size()<<" barrier="<<(first_barrier!=nullptr)<<"\n";
 for(auto* w:writes){IR::IREmitter log(block,IR::Block::InstructionList::s_iterator_to(*w));
 auto l=log.GetAttributeU32(IR::Attribute::LocalInvocationIndex);
 log.StoreBufferU32(1,log.Imm32(0),log.IAdd(l,log.Imm32(256)),w->Arg(1),{});
 log.StoreBufferU32(1,log.Imm32(0),log.IAdd(l,log.Imm32(320)),w->Arg(0),{});}
 if(!first_barrier)throw std::runtime_error("no lowered publication barrier");
 IR::IREmitter snap(block,std::next(IR::Block::InstructionList::s_iterator_to(*first_barrier)));
 auto l=snap.GetAttributeU32(IR::Attribute::LocalInvocationIndex);snap.StoreBufferU32(1,snap.Imm32(0),snap.IAdd(l,snap.Imm32(384)),snap.LaneId(),{});auto slot=snap.BitwiseAnd(l,snap.Imm32(1));
 auto x=snap.LoadShared(32,false,snap.ShiftLeftLogical(slot,snap.Imm32(2)));
 snap.StoreBufferU32(1,snap.Imm32(0),snap.IAdd(l,snap.Imm32(192)),x,{});
 std::ofstream("instrumented.ir")<<IR::DumpBlock(block);
 Optimization::CollectShaderInfoPass(program,profile);Backend::Bindings bindings{};
 auto spv=Backend::SPIRV::EmitSPIRV(profile,rt,program,bindings);std::ofstream f("micro.spv",std::ios::binary);f.write((const char*)spv.data(),spv.size()*4);
}
